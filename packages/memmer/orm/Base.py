# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from decimal import Decimal

from sqlalchemy import Numeric, String
from sqlalchemy.orm import DeclarativeBase

MYSQL_DIALECTS = ("mysql", "mariadb")


class Base(DeclarativeBase):
    # MySQL needs a length for VARCHAR and would default NUMERIC to no decimals
    type_annotation_map = {
        str: String().with_variant(String(255), *MYSQL_DIALECTS),
        Decimal: Numeric().with_variant(Numeric(10, 2), *MYSQL_DIALECTS),
    }
