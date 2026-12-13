#!/usr/bin/env python3

from decimal import Decimal

import sqlalchemy
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from memmer.orm import FixedCost, Setting
from memmer.utils.schema import upgrade_schema
from memmer import (
    AdmissionFeeKey,
    BasicFeeAdultsKey,
    BasicFeeYouthsKey,
    BasicFeeTrainersKey,
    HourlyFeeKey,
)


def main():
    connection_url = sqlalchemy.engine.URL.create(
        drivername="sqlite",
        # username="James Bond",
        # password="Shaken, not stirred",
        # host="localhost",
        database="sampleDB.sqlite",
    )
    print(connection_url)
    engine = create_engine(connection_url, echo=True)

    upgrade_schema(engine)

    with Session(bind=engine) as session:
        # The migrations have already added this one (as zero)
        hourly_fee = session.scalars(
            select(FixedCost).where(FixedCost.name == HourlyFeeKey)
        ).one()
        hourly_fee.cost = Decimal("10")

        session.add_all(
            [
                FixedCost(name=AdmissionFeeKey, cost=Decimal("15")),
                FixedCost(name=BasicFeeAdultsKey, cost=Decimal("5")),
                FixedCost(name=BasicFeeYouthsKey, cost=Decimal("4")),
                FixedCost(name=BasicFeeTrainersKey, cost=Decimal("1")),
            ]
        )

        session.add_all(
            [
                Setting(
                    name=Setting.TALLY_E2E_ID_TEMPLATE, value="Member-ID: {mem_id:06d}"
                ),
                Setting(name=Setting.TALLY_PURPOSE, value="Membership fee"),
                Setting(name=Setting.MEMBER_FACING_LANGUAGE, value="de"),
                Setting(name=Setting.TALLY_CREDITOR_NAME, value="Memmer Club"),
                Setting(
                    name=Setting.TALLY_CREDITOR_IBAN, value="DE02700100800030876808"
                ),
                Setting(name=Setting.TALLY_CREDITOR_BIC, value="PBNKDEFF"),
                Setting(name=Setting.TALLY_CREDITOR_ID, value="DE98ZZZ09999999999"),
            ]
        )

        session.commit()


if __name__ == "__main__":
    main()
