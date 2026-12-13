# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

import os
from typing import Optional, Tuple, Type

from dataclasses import dataclass, replace
from itertools import chain, repeat
from getpass import getpass

from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from sqlalchemy import URL, create_engine, event

from sshtunnel import SSHTunnelForwarder

from .config import MemmerConfig, DBBackend, ConnectType, load_config
from .schema import check_schema
from .session import register_session_for_uncommitted_state_tracking


_DEFAULT_DB_PORTS = {DBBackend.PostgreSQL: 5432, DBBackend.MySQL: 3306}


@dataclass
class SSHTunnelParameter:
    address: str
    user: str
    port: int = 22
    password: Optional[str] = None
    key: Optional[str] = None
    use_agent: Optional[bool] = False
    remote_address: str = "127.0.0.1"
    # None means the database backend's default port
    remote_port: Optional[int] = None

    @staticmethod
    def to_config(
        params: "SSHTunnelParameter", config: Optional[MemmerConfig] = None
    ) -> MemmerConfig:
        if not config:
            config = MemmerConfig()

        config.ssh_host = params.address
        config.ssh_user = params.user
        config.ssh_port = params.port
        config.ssh_key = params.key
        config.ssh_use_agent = params.use_agent

        return config

    @staticmethod
    def from_config(config: MemmerConfig) -> "SSHTunnelParameter":
        if config.ssh_host is None or config.ssh_user is None:
            raise RuntimeError(
                "Mandatory arguments for SSHTunnelParameter not present!"
            )

        params = SSHTunnelParameter(address=config.ssh_host, user=config.ssh_user)

        if config.ssh_port is not None:
            params.port = config.ssh_port
        if config.ssh_key is not None:
            params.key = config.ssh_key
        if config.ssh_use_agent is not None:
            params.use_agent = config.ssh_use_agent
        if config.db_host is not None:
            params.remote_address = config.db_host
        if config.db_port is not None:
            params.remote_port = config.db_port

        return params


@dataclass
class ConnectionParameter:
    db_backend: DBBackend
    database: str
    address: Optional[str] = None
    port: Optional[int] = None
    user: Optional[str] = None
    password: Optional[str] = None

    ssh_tunnel: Optional[SSHTunnelParameter] = None

    @staticmethod
    def to_config(
        params: "ConnectionParameter", config: Optional[MemmerConfig] = None
    ) -> MemmerConfig:
        if not config:
            config = MemmerConfig()

        config.db_backend = params.db_backend
        config.db_name = params.database
        config.db_host = params.address
        config.db_port = params.port
        config.db_user = params.user
        config.connect_type = (
            ConnectType.SSH_TUNNEL if params.ssh_tunnel else ConnectType.REGULAR
        )

        if params.ssh_tunnel:
            SSHTunnelParameter.to_config(params.ssh_tunnel, config)

        return config

    @staticmethod
    def from_config(config: MemmerConfig) -> "ConnectionParameter":
        if config.db_backend is None or config.db_name is None:
            raise RuntimeError(
                "Mandatory arguments for ConnectionParameter not present!"
            )

        params = ConnectionParameter(
            db_backend=config.db_backend, database=config.db_name
        )

        if config.db_host is not None:
            params.address = config.db_host
        if config.db_port is not None:
            params.port = config.db_port
        if config.db_user is not None:
            params.user = config.db_user

        if config.connect_type == ConnectType.SSH_TUNNEL:
            params.ssh_tunnel = SSHTunnelParameter.from_config(config)

        if params.db_backend == DBBackend.SQLite:
            params.address = None
            params.user = None
            params.port = None

        return params


def establish_ssh_tunnel(params: SSHTunnelParameter) -> SSHTunnelForwarder:
    # Note: If available, the SSH-agent will be queried for a certificate as well
    tunnel = SSHTunnelForwarder(
        ssh_address_or_host=params.address,
        ssh_port=params.port,
        ssh_username=params.user,
        ssh_password=params.password,
        ssh_pkey=params.key,
        remote_bind_address=(params.remote_address, params.remote_port),
        local_bind_address=("127.0.0.1",),
    )

    tunnel.start()

    return tunnel


# From: https://stackoverflow.com/a/7831210
def enable_foreign_key_constraint_support(dbapi_con, con_record):
    dbapi_con.execute("pragma foreign_keys=on")


class SSHTunnelError(RuntimeError):
    """Exception thrown if something goes wrong during establishing an SSH tunnel"""

    pass


class DBConnectionError(RuntimeError):
    """Exception thrown if something goes wrong when connecting to the database"""

    pass


class DBSchemaError(DBConnectionError):
    """Exception thrown if the database doesn't have the expected schema version"""

    pass


def connect(
    params: ConnectionParameter,
    enable_sql_echo: bool = False,
    verify_schema: bool = True,
) -> Tuple[Session, Optional[SSHTunnelForwarder]]:
    tunnel: Optional[SSHTunnelForwarder] = None
    address = params.address
    port = params.port

    if params.ssh_tunnel is not None:
        tunnel_params = params.ssh_tunnel
        if tunnel_params.remote_port is None:
            port = _DEFAULT_DB_PORTS.get(params.db_backend, 0)
            tunnel_params = replace(tunnel_params, remote_port=port)

        try:
            tunnel = establish_ssh_tunnel(tunnel_params)
        except Exception as e:
            raise SSHTunnelError(f"{e}")

        address = tunnel.local_bind_host
        port = tunnel.local_bind_port

    try:
        session = _open_session(params, address, port, enable_sql_echo, verify_schema)
    except BaseException:
        # Nothing else knows about the tunnel yet
        if tunnel is not None:
            tunnel.stop()
        raise

    return (session, tunnel)


def _open_session(
    params: ConnectionParameter,
    address: Optional[str],
    port: Optional[int],
    enable_sql_echo: bool,
    verify_schema: bool,
) -> Session:
    is_sqlite: bool = params.db_backend == DBBackend.SQLite

    connection_url = URL.create(
        drivername=params.db_backend.name.lower(),
        username=params.user if not is_sqlite else None,
        password=params.password if not is_sqlite else None,
        port=port if not is_sqlite else None,
        host=address if not is_sqlite else None,
        # SQLite doesn't know about "~" itself
        database=os.path.expanduser(params.database) if is_sqlite else params.database,
    )

    # Reading doesn't end a transaction, and MySQL's default isolation level would
    # keep showing the data as of the first read, hiding what others commit
    options = {}
    if params.db_backend == DBBackend.MySQL:
        options["isolation_level"] = "READ COMMITTED"

    engine = create_engine(url=connection_url, echo=enable_sql_echo, **options)

    if is_sqlite:
        # SQLite doesn't enable FK support by default (for backwards compatibility reasons)
        event.listen(engine, "connect", enable_foreign_key_constraint_support)

    try:
        try:
            # Check whether the connection can be established properly
            connection = engine.connect()
            connection.close()
        except DBAPIError as e:
            raise DBConnectionError(f"{e.orig}" if e.orig is not None else f"{e}")

        if verify_schema:
            problem = check_schema(engine)
            if problem is not None:
                raise DBSchemaError(problem)
    except BaseException:
        engine.dispose()
        raise

    session = Session(bind=engine)

    register_session_for_uncommitted_state_tracking(session)

    return session


class InteractionProvider:
    def query(self, message: str, dtype: Type):
        raise RuntimeError("Not implemented")

    def query_password(self, message: str) -> str:
        raise RuntimeError("Not implemented")


class CLIInteractionProvider(InteractionProvider):
    def query(self, message: str, dtype: Type):
        # Taken from https://stackoverflow.com/a/56081775
        if not message.endswith(" "):
            message += " "

        prompts = chain(
            [message],
            repeat(f"Invalid input - expected type {dtype.__name__}. Try again.\n"),
        )
        replies = map(input, prompts)
        valid_response = next(filter(lambda x: dtype(x), replies))

        return dtype(valid_response)

    def query_password(self, message: str) -> str:
        if not message.endswith(" "):
            message += " "

        return getpass(prompt=message)


def interactive_connect(
    params: Optional[ConnectionParameter] = None,
    interacter: InteractionProvider = CLIInteractionProvider(),
    enable_sql_echo: bool = False,
    verify_schema: bool = True,
) -> Tuple[Session, Optional[SSHTunnelForwarder]]:
    if params is None:
        config = load_config()
        params = ConnectionParameter.from_config(config)

    if params.db_backend != DBBackend.SQLite:
        if params.user is None:
            params.user = interacter.query("DB username:", str)
        # A tunnel determines address and port itself
        if params.ssh_tunnel is None:
            if params.port is None:
                params.port = interacter.query("DB port:", int)
            if params.address is None:
                params.address = interacter.query("DB address/host:", str)
        if params.password is None:
            params.password = interacter.query_password("DB password:")

    if params.ssh_tunnel is not None:
        if params.ssh_tunnel.key is None and not params.ssh_tunnel.use_agent:
            params.ssh_tunnel.password = interacter.query_password("SSH password:")

    return connect(
        params=params, enable_sql_echo=enable_sql_echo, verify_schema=verify_schema
    )
