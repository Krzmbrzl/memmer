# Memmer

`Memmer` (**mem**bership-**m**anag**er**) is a Python-based framework for membership management primarily intended for use in (small) clubs.


## Translation

<a href="https://hosted.weblate.org/engage/memmer/">
    <img src="https://hosted.weblate.org/widget/memmer/glossary/svg-badge.svg" alt="Translation status" />
</a>

Memmer uses [Weblate](https://weblate.org/) for translations. Get involved [here](https://hosted.weblate.org/engage/memmer/).


## Setup

Note: Memmer should work with any backend that [SQLAlchemy](https://www.sqlalchemy.org/) supports. However, it is strongly recommended to use a
database that supports foreign key constraints (and enables them by default!). For this reason SQLite can't be recommended for anything other than a
quick example.

### PostgreSQL

Precondition: Having a full PostgreSQL installation available. The following instructions assume a Linux host.

1. Connect to your PostgreSQL database via
```bash
sudo -u postgres psql
```
2. Create the user with which you intend to access the database and assign a password for them
```psql
CREATE USER "JamesBond" WITH PASSWORD ENCRYPTED "Shaken, not stirred";
```
3. Create the database that you intend to use (the name is arbitrary)
```psql
CREATE DATABASE "memmer_test" ENCODING "UTF-8" OWNER "JamesBond";
```
4. Exit `psql` by entering `\q`
5. Edit the [create_database.py](bin/create_database.py) script and edit set the parameters for the connection URL to
```python
connection_url = sqlalchemy.engine.URL.create(
    drivername="postgresql",
    username="JamesBond",
    password="Shaken, not stirred",
    host="localhost",
    database="memmer_test"
)
```
6. Install all required dependencies via
```bash
python3 -m pip install -r ./requirements.txt
```
7. Additionally, install the PostgreSQL-specific database driver: `python3 -m pip install "psycopg[binary]"` (for SQLAlchemy 2.0, install
   `psycopg2` instead)
8. Execute the script via `python3 bin/create_database.py` in order to have all necessary tables created for you

### MySQL / MariaDB

MySQL 8.0.16 or MariaDB 10.2 (or newer) are needed. Create a user and an empty database, install the driver via
`python3 -m pip install mysqlclient` and then proceed as for PostgreSQL (from step 5 on) with `drivername="mysql"`.

### Connecting

Now you are ready to connect to your database via the GUI. If the database lives on a remote host, it is recommended to use an SSH tunnel as that
doesn't require to open up the database to the internet itself. Instead, the client will authenticate via SSH (which is most conveniently achieved by
means of a certificate that is registered on the host) and then connect to the database from the remote host itself.

Note: If you are using the SSH tunnel authentication _without_ a certificate-based SSH authentication, then you will need enter _two different_
passwords into the GUI:
1. The password for authenticating the _database-intern_ user 
2. The password for authenticating the _remote host_ user via SSH

## Upgrading

A new version of memmer may require a new database schema. In that case, memmer refuses to connect to the database. To upgrade it

1. **Back up your database.** MySQL can't roll back schema changes, so a failed upgrade may otherwise leave it in an unusable state.
2. Make sure that nobody else is using the database.
3. Run the following from the root of the repository
```bash
alembic upgrade head
```

This upgrades the database that memmer's configuration file points to, which is the one that the GUI has been connected to last. See
[here](packages/memmer/migrations/README) for details.


## Updating used PAIN message specification

You can find up-to-date PAIN message specifications (XSD) at https://www.iso20022.org. You might have to go into their archive to find the message
version you are looking for.

Once you have downloaded it into the `resources` directory, then execute the following (with the name of your spec) from within the `packages`
directory:
```
xsdata generate ../resources/pain.008.001.11.xsd --package memmer.generated.pain
```

This requires `xsdata` to be installed via `pip3 install xsdata[cli]`
