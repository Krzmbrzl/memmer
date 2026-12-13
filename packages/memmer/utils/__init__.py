# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .time import nominal_year_diff
from .active import restrict_to_active_members, is_active, active_members
from .connection import connect, ConnectionParameter, SSHTunnelParameter
from .config import (
    ConfigKey,
    MemmerConfig,
    ConnectType,
    DBBackend,
    load_config,
    save_config,
)
from .connection import (
    DBSchemaError,
    SSHTunnelParameter,
    ConnectionParameter,
    connect,
    establish_ssh_tunnel,
    interactive_connect,
)
from .DataManager import DataManager
from .database_thread import DatabaseThread
from .session import (
    register_session_for_uncommitted_state_tracking,
    has_uncommitted_changes,
    atomic,
)
from .containers import container_unordered_equals, merge_selection
from .validation import (
    IbanProblem,
    IbanProblemKind,
    normalize_iban,
    iban_problem,
    is_valid_bic,
    is_valid_email,
    count_digits,
    is_plausible_phone_number,
    is_plausible_street_number,
)
