#!/usr/bin/env python3

# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import unittest
from unittest import mock

from memmer.orm import Member
from memmer.utils import active, active_members, is_active


class TestDefaultDate(unittest.TestCase):
    def test_today_is_determined_when_called(self):
        # As if the program had been left running
        later = datetime.datetime(2100, 1, 1)
        member = Member(
            entry_date=datetime.date(2020, 1, 1), exit_date=datetime.date(2099, 1, 1)
        )

        with mock.patch.object(active, "datetime", wraps=datetime.datetime) as clock:
            clock.now.return_value = later

            self.assertFalse(is_active(member))
            self.assertEqual(active_members([member]), [])


if __name__ == "__main__":
    unittest.main()
