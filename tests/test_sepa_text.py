# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Texts in a SEPA file may only use a restricted character set"""

import datetime
import re
import unittest
from decimal import Decimal

from memmer.queries import FeeBreakdown, FeeComponent, format_fee_summary
from memmer.queries.tally import Asset, sanitize, to_sepa_transactions

from tests.gui_case import new_member

SEPA_TEXT = re.compile(r"[A-Za-z0-9/\-?:().,'+ ]*")


def _session(name: str, amount: int, ratio: str = "1") -> FeeComponent:
    factor = Decimal(ratio)
    return FeeComponent("session", name, Decimal(amount), factor, amount * factor)


class TestSepaText(unittest.TestCase):
    def test_sanitize(self):
        for text, expected in (
            (
                "1€ (Grundbeitrag) + 28€ (Standard) + 75% * 20€ (Tanzkreis Mittwoch)",
                "1 (Grundbeitrag) + 28 (Standard) + 0.75 x 20 (Tanzkreis Mittwoch)",
            ),
            (
                "50% * (4€ + 16€) Ölmalerei & Ähnliches",
                "0.5 x (4 + 16) Oelmalerei + Aehnliches",
            ),
            ("66.67% * 30€ + 12.5% * 4€", "0.6667 x 30 + 0.125 x 4"),
            ("100% Dance_Crew… in €", "100 pct Dance Crew... in EUR"),
            ("Zoë O'Brien-Müller", "Zoe O'Brien-Mueller"),
        ):
            self.assertEqual(sanitize(text), expected)

    def test_remittance_text_of_a_transaction(self):
        member = new_member(
            "Jörg",
            id=1,
            iban="DE02700100800030876808",
            sepa_mandate_date=datetime.date(2020, 1, 1),
        )
        asset = Asset(member, "4€ (Grundbeitrag) + 75% * 22€ “Tanz”", Decimal(20), "M")

        _, (transaction,) = to_sepa_transactions([asset])

        assert transaction.rmt_inf is not None
        text = transaction.rmt_inf.ustrd[0]
        self.assertRegex(text, f"^{SEPA_TEXT.pattern}$")
        self.assertEqual(text, "4 (Grundbeitrag) + 0.75 x 22 Tanz")

    def test_length_limit_applies_to_the_encoded_text(self):
        breakdown = FeeBreakdown(
            components=[_session(f"Kürs {i}", 22, "0.75") for i in range(12)]
        )

        for limit in (140, 60):
            text = format_fee_summary(breakdown, str, limit, encode=sanitize)

            self.assertLessEqual(len(text), limit)
            self.assertEqual(sanitize(text), text)


if __name__ == "__main__":
    unittest.main()
