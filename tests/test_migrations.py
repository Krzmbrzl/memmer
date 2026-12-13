# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import datetime
import unittest
from decimal import Decimal

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session as DBSession

from memmer.orm import Base, Gender, Member, Participation, Session, Trainer
from memmer.utils.schema import upgrade_schema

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

    def create_pre_migration_database(self):
        """A database as created by memmer before it used migrations"""
        upgrade_schema(self.engine, "0001")
        with self.engine.begin() as connection:
            connection.execute(text("DROP TABLE alembic_version"))
            connection.execute(
                text(
                    "INSERT INTO sessions (id, name, membership_fee) VALUES (1,'A',16)"
                )
            )
        with DBSession(self.engine) as session:
            session.add(_member(id=1))
            session.flush()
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


class TestMigrationsPostgreSQL(TestMigrationsSQLite):
    backend = "postgresql"


class TestMigrationsMySQL(TestMigrationsSQLite):
    backend = "mysql"


if __name__ == "__main__":
    unittest.main()
