# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from typing import Callable, Tuple, List, Optional

from dataclasses import dataclass
from datetime import datetime, date
from decimal import Decimal
import os
import re

from memmer.generated.pain import (
    DirectDebitTransactionInformation32,
    PaymentIdentification6,
    ActiveOrHistoricCurrencyAndAmount,
    DirectDebitTransaction12,
    MandateRelatedInformation16,
    AccountIdentification4Choice,
    CashAccount40,
    PartyIdentification272,
    BranchAndFinancialInstitutionIdentification8,
    FinancialInstitutionIdentification23,
    RemittanceInformation22,
    GroupHeader118,
    PaymentTypeInformation29,
    ServiceLevel8Choice,
    LocalInstrument2Choice,
    SequenceType3Code,
    Party52Choice,
    PersonIdentification18,
    GenericPersonIdentification2,
    GenericFinancialIdentification1,
    PersonIdentificationSchemeName1Choice,
    PaymentInstruction45,
    PaymentMethod2Code,
    ChargeBearerType1Code,
    CustomerDirectDebitInitiationV11,
    Document,
)
from memmer.generated.pain.pain_008_001_11 import __NAMESPACE__
from memmer.orm import Member, Setting, Tally
from .fees import compute_total_fee, collect_fee_breakdown
from .fee_summary import format_fee_summary
from .maintenance import archive_onetimecosts

from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select, or_

from xsdata.models.datatype import XmlDateTime, XmlDate
from xsdata.formats.dataclass.serializers import XmlSerializer
from xsdata.formats.dataclass.serializers.config import SerializerConfig

from unidecode import unidecode


@dataclass
class CreditorInfo:
    name: str
    iban: str
    bic: str
    identification: str


@dataclass
class Asset:
    debitor: Member
    purpose: str
    amount: Decimal
    e2e_id: str


@dataclass
class TallyResult:
    """Describes a tally that was just created (but not yet committed)."""

    output_path: str
    total_amount: Decimal
    transaction_count: int


def sanitize(string: str) -> str:
    """Restricts a text to the characters that SEPA allows"""
    # unidecode doesn't apply German transliteration rules, as these letters are
    # also used outside of German. However, we assume German names.
    for umlaut, replacement in zip("äöüÄÖÜ", ("ae", "oe", "ue", "Ae", "Oe", "Ue")):
        string = string.replace(umlaut, replacement)

    # Write factors as used in fee summaries without the percent sign
    string = re.sub(
        r"(\d+(?:\.\d+)?)% \*", lambda m: f"{float(m[1]) / 100:g} x", string
    )
    string = string.replace("%", " pct").replace("*", "x").replace("&", "+")
    # Amounts go without a unit, as spelling it out after each would be too long
    string = re.sub(r"(\d) ?€", r"\1", string).replace("€", " EUR")

    string = re.sub(r"[^A-Za-z0-9/\-?:().,'+ ]", " ", unidecode(string))

    return re.sub(" +", " ", string).strip()


def to_sepa_transactions(
    assets: List[Asset],
) -> Tuple[Decimal, List[DirectDebitTransactionInformation32]]:
    transactions = []
    total = Decimal(0)

    for asset in assets:
        assert asset.amount >= 0
        if asset.amount == 0:
            continue

        total += asset.amount

        e2e_id = sanitize(asset.e2e_id.format(mem_id=asset.debitor.id))

        mandate_signed = asset.debitor.sepa_mandate_date
        assert mandate_signed != None

        if (
            not asset.debitor.account_owner is None
            and len(asset.debitor.account_owner) > 0
        ):
            account_owner = asset.debitor.account_owner
        else:
            # Shouldn't happen, but as a fallback we can always use the member's name
            account_owner = "{} {}".format(
                asset.debitor.first_name, asset.debitor.last_name
            )

        account_owner = sanitize(account_owner)
        member_name = sanitize(
            "{}, {}".format(asset.debitor.last_name, asset.debitor.first_name)
        )

        transactions.append(
            DirectDebitTransactionInformation32(
                pmt_id=PaymentIdentification6(end_to_end_id=e2e_id),
                instd_amt=ActiveOrHistoricCurrencyAndAmount(
                    ccy="EUR", value="{:.2f}".format(asset.amount)  # type: ignore
                ),
                drct_dbt_tx=DirectDebitTransaction12(
                    mndt_rltd_inf=MandateRelatedInformation16(
                        # We reuse the member ID as the SEPA mandate ID
                        mndt_id=str(asset.debitor.id),
                        dt_of_sgntr=XmlDate(
                            year=mandate_signed.year,
                            month=mandate_signed.month,
                            day=mandate_signed.day,
                        ),
                        amdmnt_ind=False,
                    )
                ),
                dbtr_agt=BranchAndFinancialInstitutionIdentification8(
                    fin_instn_id=FinancialInstitutionIdentification23(
                        othr=GenericFinancialIdentification1(id="NOTPROVIDED")
                    )
                ),
                dbtr=PartyIdentification272(nm=account_owner),
                dbtr_acct=CashAccount40(
                    id=AccountIdentification4Choice(iban=asset.debitor.iban)
                ),
                ultmt_dbtr=PartyIdentification272(nm=member_name),
                rmt_inf=RemittanceInformation22(ustrd=[sanitize(asset.purpose)[:140]]),
            )
        )

    return (total, transactions)


def assemble_monthly_fee_assets(
    session: Session,
    collection_date: date,
    clear_onetimecosts: bool = True,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    summary_translator_factory: Optional[
        Callable[[str], Callable[[str], str]]
    ] = None,
) -> List[Asset]:
    # Skip members who have already exited by the collection date right away so
    # they never enter the fee loop — unless they still owe one-time fees, which
    # are billed regardless of membership status.
    members = list(
        session.scalars(
            select(Member)
            .where(Member.sepa_mandate_date != None)
            .where(
                or_(
                    Member.exit_date == None,
                    Member.exit_date > collection_date,
                    Member.one_time_fees.any(),
                )
            )
            .order_by(Member.id.asc())
            # Eager load these associations as they are needed anyway
            .options(joinedload(Member.participating_sessions))
            .options(joinedload(Member.trained_sessions))
            .options(joinedload(Member.one_time_fees))
        ).unique()
    )

    e2e_id_template = session.scalars(
        select(Setting.value).where(Setting.name == Setting.TALLY_E2E_ID_TEMPLATE)
    ).one()
    purpose = session.scalars(
        select(Setting.value).where(Setting.name == Setting.TALLY_PURPOSE)
    ).one()

    # When a translator factory is given, each member's remittance text is a
    # computed fee breakdown in the configured member-facing language; otherwise
    # the single static purpose is reused for everyone.
    translate: Optional[Callable[[str], str]] = None
    if summary_translator_factory is not None:
        language = (
            session.scalars(
                select(Setting.value).where(
                    Setting.name == Setting.MEMBER_FACING_LANGUAGE
                )
            ).one_or_none()
            or "de"
        )
        translate = summary_translator_factory(language)

    assets: List[Asset] = []

    # Credits can no longer be entered, but may be left from before. They would
    # never be used up and thereby exempt the member from all further fees.
    credited = [
        "{}, {}".format(member.last_name, member.first_name)
        for member in members
        if any(fee.amount < 0 for fee in member.one_time_fees)
    ]
    if credited:
        raise RuntimeError(
            "One-time fees can't be negative. Please remove them for: "
            + "; ".join(credited)
        )

    total_members = len(members)
    for processed, current_member in enumerate(members, start=1):
        if translate is not None:
            breakdown = collect_fee_breakdown(
                session=session, member=current_member, target_date=collection_date
            )
            fee = breakdown.total
        else:
            breakdown = None
            fee = compute_total_fee(
                session=session, member=current_member, target_date=collection_date
            )

        if fee > 0:
            if clear_onetimecosts:
                archive_onetimecosts(session=session, member=current_member)

            if translate is not None and breakdown is not None:
                member_purpose = (
                    format_fee_summary(breakdown, translate, encode=sanitize) or purpose
                )
            else:
                member_purpose = purpose

            assets.append(
                Asset(
                    debitor=current_member,
                    purpose=member_purpose,
                    amount=fee,
                    e2e_id=e2e_id_template,
                )
            )

        if progress_callback is not None:
            progress_callback(processed, total_members)

    return assets


def create_sepa_payment_initiation_message_object(
    session: Session,
    msg_id: str,
    creditor_info: CreditorInfo,
    collection_date: date,
    assets: List[Asset],
) -> Document:
    now = datetime.now()

    e2e_id_template = session.scalars(
        select(Setting.value).where(Setting.name == Setting.TALLY_E2E_ID_TEMPLATE)
    ).one()
    purpose = session.scalars(
        select(Setting.value).where(Setting.name == Setting.TALLY_PURPOSE)
    ).one()

    total_sum, transactions = to_sepa_transactions(assets=assets)

    group_header = GroupHeader118(
        msg_id=msg_id,
        cre_dt_tm=XmlDateTime(
            year=now.year,
            month=now.month,
            day=now.day,
            hour=now.hour,
            minute=now.minute,
            second=now.second,
            fractional_second=0,
            offset=0,
        ),
        nb_of_txs=str(len(transactions)),
        ctrl_sum="{:.2f}".format(total_sum),  # type: ignore
        initg_pty=PartyIdentification272(nm=sanitize(creditor_info.name)),
    )

    payment_type = PaymentTypeInformation29(
        svc_lvl=[ServiceLevel8Choice(cd="SEPA")],
        lcl_instrm=LocalInstrument2Choice(cd="CORE"),
        seq_tp=SequenceType3Code.RCUR,
    )
    creditor = PartyIdentification272(nm=sanitize(creditor_info.name))
    creditor_account = CashAccount40(
        id=AccountIdentification4Choice(iban=creditor_info.iban)
    )
    creditor_agent = BranchAndFinancialInstitutionIdentification8(
        fin_instn_id=FinancialInstitutionIdentification23(bicfi=creditor_info.bic)
    )
    creditor_scheme_id = PartyIdentification272(
        id=Party52Choice(
            prvt_id=PersonIdentification18(
                othr=[
                    GenericPersonIdentification2(
                        id=creditor_info.identification,
                        schme_nm=PersonIdentificationSchemeName1Choice(prtry="SEPA"),
                    )
                ]
            )
        )
    )

    payment_information = PaymentInstruction45(
        pmt_inf_id=msg_id,
        pmt_mtd=PaymentMethod2Code.DD,
        btch_bookg=True,
        nb_of_txs=str(len(transactions)),
        ctrl_sum="{:.2f}".format(total_sum),  # type: ignore
        pmt_tp_inf=payment_type,
        reqd_colltn_dt=XmlDate(
            year=collection_date.year,
            month=collection_date.month,
            day=collection_date.day,
        ),
        cdtr=creditor,
        cdtr_acct=creditor_account,
        cdtr_agt=creditor_agent,
        chrg_br=ChargeBearerType1Code.SLEV,
        cdtr_schme_id=creditor_scheme_id,
        drct_dbt_tx_inf=transactions,
    )

    init = CustomerDirectDebitInitiationV11(
        grp_hdr=group_header,
        pmt_inf=[payment_information],
    )

    return Document(cstmr_drct_dbt_initn=init)


def serialize_sepa_message(doc: Document) -> str:
    namespace = __NAMESPACE__
    config = SerializerConfig(
        pretty_print=True, schema_location=namespace + " pain.008.001.11.xsd"
    )
    serializer = XmlSerializer(config=config)
    return serializer.render(doc, ns_map={None: namespace})


def create_tally(
    session: Session,
    output_dir: str,
    collection_date: date,
    assets: Optional[List[Asset]] = None,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    summary_translator_factory: Optional[
        Callable[[str], Callable[[str], str]]
    ] = None,
) -> TallyResult:
    creditor_name = (
        session.scalars(
            select(Setting).where(Setting.name == Setting.TALLY_CREDITOR_NAME)
        )
        .one()
        .value
    )
    creditor_iban = (
        session.scalars(
            select(Setting).where(Setting.name == Setting.TALLY_CREDITOR_IBAN)
        )
        .one()
        .value
    )
    creditor_bic = (
        session.scalars(
            select(Setting).where(Setting.name == Setting.TALLY_CREDITOR_BIC)
        )
        .one()
        .value
    )
    creditor_id = (
        session.scalars(
            select(Setting).where(Setting.name == Setting.TALLY_CREDITOR_ID)
        )
        .one()
        .value
    )

    now = datetime.now()
    message_id = "Memmer-{}-{:02d}-{:02d}-{:02d}".format(
        now.date().isoformat(), now.hour, now.minute, now.second
    )

    if assets is None:
        # Assume that we want to create a regular monthly tally
        assets = assemble_monthly_fee_assets(
            session=session,
            collection_date=collection_date,
            clear_onetimecosts=True,
            progress_callback=progress_callback,
            summary_translator_factory=summary_translator_factory,
        )

    message = create_sepa_payment_initiation_message_object(
        session=session,
        msg_id=message_id,
        creditor_info=CreditorInfo(
            name=creditor_name,
            iban=creditor_iban,
            bic=creditor_bic,
            identification=creditor_id,
        ),
        collection_date=collection_date,
        assets=assets,
    )

    serialized_message = serialize_sepa_message(message)

    output_path = os.path.join(output_dir, message_id + ".xml")
    # The XML declares this encoding
    with open(output_path, "w", encoding="utf-8") as out_file:
        out_file.write(serialized_message)

    group_header = message.cstmr_drct_dbt_initn.grp_hdr
    total_amount = Decimal(group_header.ctrl_sum)  # type: ignore
    tally = Tally(
        creation_time=now,
        collection_date=collection_date,
        total_amount=total_amount,
        contents=serialized_message,
    )
    session.add(tally)

    return TallyResult(
        output_path=output_path,
        total_amount=total_amount,
        transaction_count=int(group_header.nb_of_txs),  # type: ignore
    )
