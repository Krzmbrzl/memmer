# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import unittest
from decimal import Decimal

import sqlalchemy
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session as DBSession

from memmer.orm import (
    Base,
    FixedCost,
    Gender,
    Member,
    Participation,
    Session,
    Trainer,
)
from memmer.queries import Rule, legacy_discount_rules, load_rules
from memmer.utils.schema import downgrade_schema, upgrade_schema

from tests.db_backends import DatabaseTestCase


def _member(**kwargs) -> Member:
    values = dict(
        first_name="Ada",
        last_name="Lovelace",
        birthday=datetime.date(1990, 1, 1),
        gender=Gender.Female,
        street="Street",
        street_number="1",
        postal_code="01067",
        city="Dresden",
        entry_date=datetime.date(2020, 1, 1),
    )
    values.update(kwargs)
    return Member(**values)


class TestMigrationsSQLite(DatabaseTestCase):
    def assert_matches_models(self):
        with self.engine.connect() as connection:
            context = MigrationContext.configure(connection)
            self.assertEqual(compare_metadata(context, Base.metadata), [])

    def assert_foreign_keys_enforced(self):
        if self.backend == "sqlite":
            with self.engine.connect() as connection:
                enforced = connection.execute(text("PRAGMA foreign_keys")).scalar()
            self.assertEqual(enforced, 1)

    def insert_old_member(self, connection, honorary: bool = False, **kwargs):
        """Adds a member as stored before honorary membership became a discount"""
        member = _member(**kwargs)
        values = {key: value for key, value in vars(member).items() if key[0] != "_"}
        values.pop("relatives")
        values["gender"] = member.gender.name
        values["is_honorary_member"] = honorary
        columns = [
            (
                sqlalchemy.column(name, sqlalchemy.Date())
                if isinstance(value, datetime.date)
                else sqlalchemy.column(name)
            )
            for name, value in values.items()
        ]
        connection.execute(sqlalchemy.table("members", *columns).insert(), values)

    def create_pre_migration_database(self):
        """A database as created by memmer before it used migrations"""
        upgrade_schema(self.engine, "0001")
        with self.engine.begin() as connection:
            connection.execute(text("DROP TABLE alembic_version"))
            connection.execute(
                text("INSERT INTO sessions (name, membership_fee) VALUES ('A', 16)")
            )
            self.insert_old_member(connection, id=1)
        with DBSession(self.engine) as session:
            session.add_all(
                [
                    Participation(member_id=1, session_id=1),
                    Trainer(member_id=1, session_id=1),
                ]
            )
            session.commit()

    def assert_data_present(self):
        with DBSession(self.engine) as session:
            self.assertEqual(session.scalars(select(Member.first_name)).all(), ["Ada"])
            self.assertEqual(
                session.execute(select(Session.name, Session.membership_fee)).all(),
                [("A", Decimal(16))],
            )
            self.assertEqual(len(session.scalars(select(Participation)).all()), 1)
            self.assertEqual(len(session.scalars(select(Trainer)).all()), 1)

    def test_empty_database(self):
        upgrade_schema(self.engine)

        self.assert_matches_models()
        self.assert_foreign_keys_enforced()

    def test_existing_database_keeps_its_data(self):
        self.create_pre_migration_database()

        upgrade_schema(self.engine)

        self.assert_data_present()
        self.assert_matches_models()
        self.assert_foreign_keys_enforced()

    def test_missing_tables_are_added(self):
        self.create_pre_migration_database()
        with self.engine.begin() as connection:
            connection.execute(text("DROP TABLE tallies"))

        upgrade_schema(self.engine)

        self.assertIn("tallies", inspect(self.engine).get_table_names())
        self.assert_data_present()

    def add_hourly_session(self):
        with DBSession(self.engine) as session:
            session.query(FixedCost).filter_by(name="Hourly fee").one().cost = Decimal(
                "10.02"
            )
            hourly = Session(name="B", duration=Decimal("0.25"))
            hourly.members = [session.get_one(Member, 1)]
            session.add(hourly)
            session.commit()

    def assert_has_legacy_discounts(self):
        with DBSession(self.engine) as session:
            stored = [{**vars(rule), "id": None} for rule in load_rules(session)]

        self.assertEqual(
            stored, [vars(Rule.from_row(row)) for row in legacy_discount_rules()]
        )

    def test_new_database_has_no_discounts(self):
        upgrade_schema(self.engine)

        with DBSession(self.engine) as session:
            self.assertEqual(load_rules(session), [])

    def test_database_with_members_keeps_its_discounts(self):
        self.create_pre_migration_database()

        upgrade_schema(self.engine)

        self.assert_has_legacy_discounts()

    def test_database_with_fees_keeps_its_discounts(self):
        upgrade_schema(self.engine, "0002")
        with DBSession(self.engine) as session:
            session.add(FixedCost(name="Basic fee (adults)", cost=Decimal(5)))
            session.commit()

        upgrade_schema(self.engine)

        self.assert_has_legacy_discounts()

    def honorary_member_ids(self):
        query = text(
            "SELECT member_id FROM member_discounts JOIN discount_rules "
            "ON rule_id = discount_rules.id WHERE name = 'Honorary members'"
        )
        with self.engine.connect() as connection:
            return connection.execute(query).scalars().all()

    def test_honorary_members_get_the_discount(self):
        self.create_pre_migration_database()
        with self.engine.begin() as connection:
            self.insert_old_member(connection, id=2, honorary=True)

        upgrade_schema(self.engine)

        self.assertEqual(self.honorary_member_ids(), [2])
        self.assert_matches_models()

        downgrade_schema(self.engine, "0003")

        query = text("SELECT id FROM members WHERE is_honorary_member")
        with self.engine.connect() as connection:
            self.assertEqual(connection.execute(query).scalars().all(), [2])

        upgrade_schema(self.engine)

        self.assertEqual(self.honorary_member_ids(), [2])

    def test_upgrade_adds_hourly_rate(self):
        self.create_pre_migration_database()

        upgrade_schema(self.engine)

        with DBSession(self.engine) as session:
            rate = session.scalars(select(FixedCost)).one()
            self.assertEqual((rate.name, rate.cost), ("Hourly fee", Decimal(0)))

    def test_session_needs_exactly_one_of_fee_and_duration(self):
        upgrade_schema(self.engine)

        for values in ({}, {"membership_fee": Decimal(1), "duration": Decimal(1)}):
            with DBSession(self.engine) as session:
                session.add(Session(name="A", **values))
                with self.assertRaises(DBAPIError):
                    session.commit()

    def test_downgrade_turns_hourly_into_fixed_fees(self):
        self.create_pre_migration_database()
        upgrade_schema(self.engine)
        self.add_hourly_session()

        downgrade_schema(self.engine, "0001")

        with self.engine.connect() as connection:
            fees = connection.execute(
                text("SELECT name, membership_fee FROM sessions ORDER BY name")
            ).all()
            participations = connection.execute(
                text("SELECT COUNT(*) FROM participations")
            ).scalar()
        self.assertEqual(
            [(name, round(float(fee), 2)) for name, fee in fees],
            [("A", 16.0), ("B", 2.51)],
        )
        self.assertEqual(participations, 2)
        self.assert_foreign_keys_enforced()

        # And it can be upgraded again
        upgrade_schema(self.engine)
        self.assert_matches_models()


class TestMigrationsPostgreSQL(TestMigrationsSQLite):
    backend = "postgresql"


class TestMigrationsMySQL(TestMigrationsSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()
