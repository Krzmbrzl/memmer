# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import shutil
import subprocess
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from xsdata.formats.dataclass.parsers import XmlParser

from memmer.generated.pain import Document
from memmer.orm import Base, Setting
from memmer.queries.tally import Asset, create_tally

from tests.gui_case import new_member

SCHEMA = Path(__file__).parent.parent / "resources" / "pain.008.001.11.xsd"


class TestPainMessage(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        with Session(engine) as session:
            session.add_all(
                Setting(name=name, value=value)
                for name, value in (
                    (Setting.TALLY_E2E_ID_TEMPLATE, "M{mem_id}"),
                    (Setting.TALLY_PURPOSE, "Fee"),
                    (Setting.TALLY_CREDITOR_NAME, "Club"),
                    (Setting.TALLY_CREDITOR_IBAN, "DE02700100800030876808"),
                    (Setting.TALLY_CREDITOR_BIC, "PBNKDEFF"),
                    (Setting.TALLY_CREDITOR_ID, "DE98ZZZ09999999999"),
                )
            )
            member = new_member(
                iban="DE02120300000000202051",
                bic="BYLADEM1001",
                account_owner="Ada Test",
                sepa_mandate_date=datetime.date(2020, 1, 1),
            )
            session.add(member)
            session.commit()

            result = create_tally(
                session,
                directory.name,
                datetime.date(2030, 1, 15),
                assets=[Asset(member, "Fee", Decimal("16.00"), "M{mem_id}")],
            )
            self.path = Path(result.output_path)

    def test_can_be_read_back(self):
        document = XmlParser().from_string(
            self.path.read_text(encoding="utf-8"), Document
        )

        (payment,) = document.cstmr_drct_dbt_initn.pmt_inf
        (transaction,) = payment.drct_dbt_tx_inf
        self.assertEqual(payment.cdtr_agt.fin_instn_id.bicfi, "PBNKDEFF")
        self.assertEqual(transaction.instd_amt.value, Decimal("16.00"))

    @unittest.skipUnless(shutil.which("xmllint"), "xmllint isn't installed")
    def test_is_valid(self):
        check = subprocess.run(
            ["xmllint", "--noout", "--schema", str(SCHEMA), str(self.path)],
            capture_output=True,
            text=True,
        )

        self.assertEqual(check.returncode, 0, check.stderr)


if __name__ == "__main__":
    unittest.main()
