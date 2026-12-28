# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_MailSettingsDialog import Ui_MailSettingsDialog

from dataclasses import replace
from typing import Dict

from PySide6.QtWidgets import QMessageBox

from memmer.gui import MemmerDialog
from memmer.mail import (
    PLACEHOLDERS,
    MailAccount,
    MailTemplate,
    Security,
    TemplateError,
    default_template,
    render,
    store_password,
    validate_template,
)
from memmer.orm import MailKind, Setting
from memmer.queries import (
    load_account,
    load_setting,
    load_template,
    mail_language,
    save_account,
    save_setting,
    save_template,
)
from memmer.utils import atomic, is_valid_email

_KINDS = (MailKind.ENTRY, MailKind.EXIT)


class MailSettingsDialog(MemmerDialog, Ui_MailSettingsDialog):
    """Edits the mail account and the templates. Like other settings, they are
    only persisted by the next commit. User name and password are kept on this
    computer."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        self.security_combo.addItem("STARTTLS", Security.STARTTLS.value)
        self.security_combo.addItem("TLS", Security.TLS.value)
        self.kind_combo.addItem(self.tr("Entry confirmation"))
        self.kind_combo.addItem(self.tr("Exit confirmation"))
        self.placeholder_label.setText(
            self.tr("Placeholders: {placeholders}").format(
                placeholders=", ".join("$" + name for name in PLACEHOLDERS)
            )
        )

        self.__load()
        self.__shown = self.kind_combo.currentIndex()
        self.__show_template()

        self.__connect_signals()

    def __connect_signals(self):
        self.kind_combo.currentIndexChanged.connect(self.__kind_changed)
        self.subject_edit.textChanged.connect(lambda _: self.__update_preview())
        self.body_edit.textChanged.connect(self.__update_preview)
        self.reset_button.clicked.connect(self.__restore_default)
        self.cancel_button.clicked.connect(self.reject)
        self.save_button.clicked.connect(self.__save_triggered)

    def __load(self):
        def load(session):
            return (
                load_account(session),
                [load_template(session, kind) for kind in _KINDS],
                mail_language(session),
                load_setting(session, Setting.CLUB_NAME) or "",
                load_setting(session, Setting.CLUB_CONTACT_PERSON) or "",
            )

        account, templates, self.__language, club_name, contact = self.db().run_sync(
            load
        )
        self.__account: MailAccount = account
        self.__stored_templates = templates
        self.__templates = [replace(template) for template in templates]
        self.__stored_club: Dict[str, str] = {
            Setting.CLUB_NAME: club_name,
            Setting.CLUB_CONTACT_PERSON: contact,
        }

        self.host_edit.setText(account.host)
        self.port_edit.setValue(account.port)
        self.security_combo.setCurrentIndex(
            self.security_combo.findData(account.security.value)
        )
        self.sender_address_edit.setText(account.sender_address)
        self.sender_name_edit.setText(account.sender_name)
        self.reply_to_edit.setText(account.reply_to)
        self.delay_edit.setValue(account.delay)
        self.club_name_edit.setText(club_name)
        self.contact_person_edit.setText(contact)
        self.user_edit.setText(self.config().mail_user or "")

    def __keep_shown_template(self):
        self.__templates[self.__shown] = MailTemplate(
            subject=self.subject_edit.text(),
            body=self.body_edit.toPlainText(),
            enabled=self.enabled_checkbox.isChecked(),
        )

    def __show_template(self):
        template = self.__templates[self.__shown]
        self.enabled_checkbox.setChecked(template.enabled)
        self.subject_edit.setText(template.subject)
        self.body_edit.setPlainText(template.body)
        self.__update_preview()

    def __kind_changed(self, index: int):
        self.__keep_shown_template()
        self.__shown = index
        self.__show_template()

    def __restore_default(self):
        default = default_template(_KINDS[self.__shown].value, self.__language)
        self.subject_edit.setText(default.subject)
        self.body_edit.setPlainText(default.body)

    def __update_preview(self):
        sample = {
            "first_name": "Erika",
            "last_name": "Mustermann",
            "entry_date": "01.01.2030",
            "exit_date": "31.12.2030",
            "sessions": "Judo",
            "monthly_fee": "10,00 €",
            "club_name": self.club_name_edit.text(),
            "contact_person": self.contact_person_edit.text(),
        }
        try:
            text = "{}\n\n{}".format(
                render(self.subject_edit.text(), sample),
                render(self.body_edit.toPlainText(), sample),
            )
        except TemplateError as error:
            text = str(error)

        self.preview.setPlainText(text)

    def __entered_account(self) -> MailAccount:
        return MailAccount(
            host=self.host_edit.text().strip(),
            port=self.port_edit.value(),
            security=Security(self.security_combo.currentData()),
            sender_address=self.sender_address_edit.text().strip(),
            sender_name=self.sender_name_edit.text().strip(),
            reply_to=self.reply_to_edit.text().strip(),
            delay=round(self.delay_edit.value(), 2),
        )

    def __problem(self, account: MailAccount) -> str:
        for address in (account.sender_address, account.reply_to):
            if address and not is_valid_email(address):
                return self.tr("'{address}' is not a valid mail address").format(
                    address=address
                )

        for template in self.__templates:
            try:
                validate_template(template.subject)
                validate_template(template.body)
            except TemplateError as error:
                return str(error)

        return ""

    def __save_triggered(self):
        self.__keep_shown_template()
        account = self.__entered_account()

        problem = self.__problem(account)
        if problem:
            QMessageBox.warning(self, self.tr("Invalid settings"), problem)
            return

        self.__save_login(account)

        # Unchanged defaults aren't stored, so that they follow the language
        templates = [
            (kind, template)
            for kind, template, stored in zip(
                _KINDS, self.__templates, self.__stored_templates
            )
            if template != stored
        ]
        club = {
            name: edit.text().strip()
            for name, edit in (
                (Setting.CLUB_NAME, self.club_name_edit),
                (Setting.CLUB_CONTACT_PERSON, self.contact_person_edit),
            )
            if edit.text().strip() != self.__stored_club[name]
        }
        changed_account = account != self.__account

        if not (templates or club or changed_account):
            self.accept()
            return

        def save(session):
            assert session is not None
            with atomic(session):
                if changed_account:
                    save_account(session, account)
                for kind, template in templates:
                    save_template(session, kind, template)
                for name, value in club.items():
                    save_setting(session, name, value)
                session.flush()

        def on_error(error):
            QMessageBox.critical(
                self,
                self.tr("Database error"),
                self.tr("The operation failed. Reason given:\n{error}").format(
                    error=error
                ),
            )

        self.submit_once(
            save,
            [self.save_button],
            on_success=lambda _: self.accept(),
            on_error=on_error,
        )

    def __save_login(self, account: MailAccount):
        """Stores user name and password on this computer"""
        user = self.user_edit.text().strip()
        self.config().mail_user = user or None

        password = self.password_edit.text()
        if user and password and not store_password(account.host, user, password):
            QMessageBox.warning(
                self,
                self.tr("Password not stored"),
                self.tr(
                    "No credential store is available. You will be asked for the "
                    "password when sending."
                ),
            )
