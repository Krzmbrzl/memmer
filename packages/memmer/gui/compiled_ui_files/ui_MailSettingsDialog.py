# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'MailSettingsDialog.ui'
##
## Created by: Qt User Interface Compiler version 6.10.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
    QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QPlainTextEdit, QPushButton, QSizePolicy,
    QSpacerItem, QSpinBox, QTabWidget, QVBoxLayout,
    QWidget)

class Ui_MailSettingsDialog(object):
    def setupUi(self, MailSettingsDialog):
        if not MailSettingsDialog.objectName():
            MailSettingsDialog.setObjectName(u"MailSettingsDialog")
        MailSettingsDialog.resize(640, 640)
        self.verticalLayout = QVBoxLayout(MailSettingsDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.tabs = QTabWidget(MailSettingsDialog)
        self.tabs.setObjectName(u"tabs")
        self.account_tab = QWidget()
        self.account_tab.setObjectName(u"account_tab")
        self.accountLayout = QFormLayout(self.account_tab)
        self.accountLayout.setObjectName(u"accountLayout")
        self.host_label = QLabel(self.account_tab)
        self.host_label.setObjectName(u"host_label")

        self.accountLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.host_label)

        self.host_edit = QLineEdit(self.account_tab)
        self.host_edit.setObjectName(u"host_edit")

        self.accountLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.host_edit)

        self.port_label = QLabel(self.account_tab)
        self.port_label.setObjectName(u"port_label")

        self.accountLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.port_label)

        self.port_edit = QSpinBox(self.account_tab)
        self.port_edit.setObjectName(u"port_edit")
        self.port_edit.setMinimum(1)
        self.port_edit.setMaximum(65535)

        self.accountLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.port_edit)

        self.security_label = QLabel(self.account_tab)
        self.security_label.setObjectName(u"security_label")

        self.accountLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.security_label)

        self.security_combo = QComboBox(self.account_tab)
        self.security_combo.setObjectName(u"security_combo")

        self.accountLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.security_combo)

        self.sender_address_label = QLabel(self.account_tab)
        self.sender_address_label.setObjectName(u"sender_address_label")

        self.accountLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.sender_address_label)

        self.sender_address_edit = QLineEdit(self.account_tab)
        self.sender_address_edit.setObjectName(u"sender_address_edit")

        self.accountLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.sender_address_edit)

        self.sender_name_label = QLabel(self.account_tab)
        self.sender_name_label.setObjectName(u"sender_name_label")

        self.accountLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.sender_name_label)

        self.sender_name_edit = QLineEdit(self.account_tab)
        self.sender_name_edit.setObjectName(u"sender_name_edit")

        self.accountLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.sender_name_edit)

        self.reply_to_label = QLabel(self.account_tab)
        self.reply_to_label.setObjectName(u"reply_to_label")

        self.accountLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.reply_to_label)

        self.reply_to_edit = QLineEdit(self.account_tab)
        self.reply_to_edit.setObjectName(u"reply_to_edit")

        self.accountLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.reply_to_edit)

        self.delay_label = QLabel(self.account_tab)
        self.delay_label.setObjectName(u"delay_label")

        self.accountLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.delay_label)

        self.delay_edit = QDoubleSpinBox(self.account_tab)
        self.delay_edit.setObjectName(u"delay_edit")

        self.accountLayout.setWidget(6, QFormLayout.ItemRole.FieldRole, self.delay_edit)

        self.club_name_label = QLabel(self.account_tab)
        self.club_name_label.setObjectName(u"club_name_label")

        self.accountLayout.setWidget(7, QFormLayout.ItemRole.LabelRole, self.club_name_label)

        self.club_name_edit = QLineEdit(self.account_tab)
        self.club_name_edit.setObjectName(u"club_name_edit")

        self.accountLayout.setWidget(7, QFormLayout.ItemRole.FieldRole, self.club_name_edit)

        self.contact_person_label = QLabel(self.account_tab)
        self.contact_person_label.setObjectName(u"contact_person_label")

        self.accountLayout.setWidget(8, QFormLayout.ItemRole.LabelRole, self.contact_person_label)

        self.contact_person_edit = QLineEdit(self.account_tab)
        self.contact_person_edit.setObjectName(u"contact_person_edit")

        self.accountLayout.setWidget(8, QFormLayout.ItemRole.FieldRole, self.contact_person_edit)

        self.user_label = QLabel(self.account_tab)
        self.user_label.setObjectName(u"user_label")

        self.accountLayout.setWidget(9, QFormLayout.ItemRole.LabelRole, self.user_label)

        self.user_edit = QLineEdit(self.account_tab)
        self.user_edit.setObjectName(u"user_edit")

        self.accountLayout.setWidget(9, QFormLayout.ItemRole.FieldRole, self.user_edit)

        self.password_label = QLabel(self.account_tab)
        self.password_label.setObjectName(u"password_label")

        self.accountLayout.setWidget(10, QFormLayout.ItemRole.LabelRole, self.password_label)

        self.password_edit = QLineEdit(self.account_tab)
        self.password_edit.setObjectName(u"password_edit")
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)

        self.accountLayout.setWidget(10, QFormLayout.ItemRole.FieldRole, self.password_edit)

        self.tabs.addTab(self.account_tab, "")
        self.template_tab = QWidget()
        self.template_tab.setObjectName(u"template_tab")
        self.templateLayout = QVBoxLayout(self.template_tab)
        self.templateLayout.setObjectName(u"templateLayout")
        self.kind_combo = QComboBox(self.template_tab)
        self.kind_combo.setObjectName(u"kind_combo")

        self.templateLayout.addWidget(self.kind_combo)

        self.enabled_checkbox = QCheckBox(self.template_tab)
        self.enabled_checkbox.setObjectName(u"enabled_checkbox")

        self.templateLayout.addWidget(self.enabled_checkbox)

        self.subject_edit = QLineEdit(self.template_tab)
        self.subject_edit.setObjectName(u"subject_edit")

        self.templateLayout.addWidget(self.subject_edit)

        self.body_edit = QPlainTextEdit(self.template_tab)
        self.body_edit.setObjectName(u"body_edit")

        self.templateLayout.addWidget(self.body_edit)

        self.placeholder_label = QLabel(self.template_tab)
        self.placeholder_label.setObjectName(u"placeholder_label")
        self.placeholder_label.setWordWrap(True)

        self.templateLayout.addWidget(self.placeholder_label)

        self.preview = QPlainTextEdit(self.template_tab)
        self.preview.setObjectName(u"preview")
        self.preview.setReadOnly(True)

        self.templateLayout.addWidget(self.preview)

        self.templateButtonLayout = QHBoxLayout()
        self.templateButtonLayout.setObjectName(u"templateButtonLayout")
        self.reset_button = QPushButton(self.template_tab)
        self.reset_button.setObjectName(u"reset_button")

        self.templateButtonLayout.addWidget(self.reset_button)

        self.buttonSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.templateButtonLayout.addItem(self.buttonSpacer)


        self.templateLayout.addLayout(self.templateButtonLayout)

        self.tabs.addTab(self.template_tab, "")

        self.verticalLayout.addWidget(self.tabs)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.buttonSpacer1 = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.buttonSpacer1)

        self.cancel_button = QPushButton(MailSettingsDialog)
        self.cancel_button.setObjectName(u"cancel_button")

        self.buttonLayout.addWidget(self.cancel_button)

        self.save_button = QPushButton(MailSettingsDialog)
        self.save_button.setObjectName(u"save_button")

        self.buttonLayout.addWidget(self.save_button)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(MailSettingsDialog)
    # setupUi

    def retranslateUi(self, MailSettingsDialog):
        MailSettingsDialog.setWindowTitle(QCoreApplication.translate("MailSettingsDialog", u"Mail settings", None))
        self.host_label.setText(QCoreApplication.translate("MailSettingsDialog", u"SMTP server", None))
        self.port_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Port", None))
        self.security_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Encryption", None))
        self.sender_address_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Sender address", None))
        self.sender_name_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Sender name", None))
        self.reply_to_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Reply-to address", None))
        self.delay_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Pause between mails", None))
        self.delay_edit.setSuffix(QCoreApplication.translate("MailSettingsDialog", u" s", None))
        self.club_name_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Club name", None))
        self.contact_person_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Contact person", None))
        self.user_label.setText(QCoreApplication.translate("MailSettingsDialog", u"User name (this computer)", None))
        self.password_label.setText(QCoreApplication.translate("MailSettingsDialog", u"Password (this computer)", None))
        self.password_edit.setPlaceholderText(QCoreApplication.translate("MailSettingsDialog", u"Leave empty to keep the stored one", None))
        self.tabs.setTabText(self.tabs.indexOf(self.account_tab), QCoreApplication.translate("MailSettingsDialog", u"Account", None))
        self.enabled_checkbox.setText(QCoreApplication.translate("MailSettingsDialog", u"Prepare this mail automatically", None))
        self.reset_button.setText(QCoreApplication.translate("MailSettingsDialog", u"Restore default text", None))
        self.tabs.setTabText(self.tabs.indexOf(self.template_tab), QCoreApplication.translate("MailSettingsDialog", u"Templates", None))
        self.cancel_button.setText(QCoreApplication.translate("MailSettingsDialog", u"Cancel", None))
        self.save_button.setText(QCoreApplication.translate("MailSettingsDialog", u"Save", None))
    # retranslateUi

