# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""The mail password, kept in the operating system's credential store"""

from typing import Optional


def _service(host: str) -> str:
    # The host is part of the key: it comes from the shared database, and a
    # changed one must not be sent a password that was stored for another
    return f"memmer-mail:{host}"


def load_password(host: str, user: str) -> Optional[str]:
    """None if there is no stored password or no usable credential store"""
    try:
        import keyring

        return keyring.get_password(_service(host), user)
    except Exception:  # noqa: BLE001 - missing package or backend
        return None


def store_password(host: str, user: str, password: str) -> bool:
    """Returns whether the password could be stored"""
    try:
        import keyring

        keyring.set_password(_service(host), user, password)
    except Exception:  # noqa: BLE001 - missing package or backend
        return False

    return True
