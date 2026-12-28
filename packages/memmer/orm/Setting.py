# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from .Base import Base, MYSQL_DIALECTS


class Setting(Base):
    __tablename__ = "settings"

    name: Mapped[str] = mapped_column(primary_key=True)
    # May hold long JSON documents
    value: Mapped[str] = mapped_column(String().with_variant(Text(), *MYSQL_DIALECTS))

    TALLY_E2E_ID_TEMPLATE = "tally_end_to_end_template"
    TALLY_PURPOSE = "tally_purpose"
    # Language (locale code, e.g. "de") for text generated to be shown to
    # members, independent of the GUI language.
    MEMBER_FACING_LANGUAGE = "member_facing_language"
    TALLY_CREDITOR_NAME = "tally_creditor_name"
    TALLY_CREDITOR_IBAN = "tally_creditor_iban"
    TALLY_CREDITOR_BIC = "tally_creditor_bic"
    TALLY_CREDITOR_ID = "tally_creditor_identification"

    # JSON-encoded list of named column-selection templates for member lists.
    MEMBER_LIST_TEMPLATES = "member_list_templates"

    # JSON-encoded mail templates and account (without any credentials)
    MAIL_TEMPLATE_ENTRY = "mail_template_entry"
    MAIL_TEMPLATE_EXIT = "mail_template_exit"
    MAIL_ACCOUNT = "mail_account"

    CLUB_NAME = "club_name"
    CLUB_NUMBER = "club_number"
    CLUB_FOUNDING_YEAR = "club_founding_year"
    CLUB_CONTACT_PERSON = "club_contact_person"
    CLUB_ASSOCIATION = "club_association"
    CLUB_ASSOCIATION_NUMERIC = "club_association_numeric"
