# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime


def nominal_year_diff(first: datetime.date, second: datetime.date) -> int:
    """Computes how many years lie between the first and second date (nominally)"""
    years = second.year - first.year

    if second.month < first.month:
        years -= 1
    elif second.month == first.month and second.day < first.day:
        years -= 1

    return years


def min_collection_date(today: datetime.date) -> datetime.date:
    """The earliest date on which direct debits created today can be collected"""
    return today + datetime.timedelta(days=2)


def suggested_collection_month(today: datetime.date) -> tuple[int, int]:
    """Year and month of the collection to prepare: the current one, until late in
    the month"""
    if today.day <= 20:
        return (today.year, today.month)
    if today.month == 12:
        return (today.year + 1, 1)
    return (today.year, today.month + 1)


def collection_date_for(year: int, month: int, today: datetime.date) -> datetime.date:
    """The first possible collection date in (or after) the given month"""
    date = max(min_collection_date(today), datetime.date(year, month, 1))

    # Banks don't collect on Saturdays or Sundays
    if date.weekday() >= 5:
        date += datetime.timedelta(days=7 - date.weekday())

    return date
