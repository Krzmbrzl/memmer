# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

"""Mail templates with ``$placeholder`` substitution.

``string.Template`` is used on purpose: templates are stored in the shared
database, and it can't evaluate anything."""

import os
from dataclasses import dataclass
from string import Template
from typing import List, Mapping

PLACEHOLDERS = (
    "first_name",
    "last_name",
    "entry_date",
    "exit_date",
    "sessions",
    "monthly_fee",
    "club_name",
    "contact_person",
)

_DEFAULTS_DIR = os.path.join(os.path.dirname(os.path.realpath(__file__)), "defaults")


class TemplateError(ValueError):
    """A template uses something that can't be substituted"""

    def __init__(self, problems: List[str]):
        super().__init__("Invalid placeholders: " + ", ".join(problems))
        self.problems = problems


@dataclass
class MailTemplate:
    subject: str
    body: str
    enabled: bool = False


def used_placeholders(text: str) -> set[str]:
    return {
        match.group("named") or match.group("braced")
        for match in Template.pattern.finditer(text)
        if match.group("named") or match.group("braced")
    }


def validate_template(text: str) -> None:
    """Raises a TemplateError if ``text`` can't be rendered"""
    problems = sorted(
        "$" + name for name in used_placeholders(text) if name not in PLACEHOLDERS
    )
    if any(
        match.group("invalid") is not None for match in Template.pattern.finditer(text)
    ):
        problems.append("$ (write $$ for a dollar sign)")

    if problems:
        raise TemplateError(problems)


def render(text: str, values: Mapping[str, str]) -> str:
    validate_template(text)

    return Template(text).substitute(
        {name: values.get(name, "") for name in PLACEHOLDERS}
    )


def default_template(kind: str, language: str) -> MailTemplate:
    """The template shipped with memmer, in English if there is none for
    ``language``"""
    for candidate in (language[:2], "en"):
        path = os.path.join(_DEFAULTS_DIR, candidate, f"{kind}.txt")
        if os.path.isfile(path):
            break

    with open(path, encoding="utf-8") as file:
        # The first line is the subject, followed by an empty one
        subject, _, body = file.read().split("\n", 2)

    return MailTemplate(subject=subject, body=body)
