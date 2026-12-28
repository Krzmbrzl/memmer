# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'MailOutboxDialog.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QHBoxLayout,
    QHeaderView, QLabel, QPlainTextEdit, QProgressBar,
    QPushButton, QSizePolicy, QSpacerItem, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)

class Ui_MailOutboxDialog(object):
    def setupUi(self, MailOutboxDialog):
        if not MailOutboxDialog.objectName():
            MailOutboxDialog.setObjectName(u"MailOutboxDialog")
        MailOutboxDialog.resize(820, 600)
        self.verticalLayout = QVBoxLayout(MailOutboxDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.message_table = QTableWidget(MailOutboxDialog)
        self.message_table.setObjectName(u"message_table")

        self.verticalLayout.addWidget(self.message_table)

        self.preview = QPlainTextEdit(MailOutboxDialog)
        self.preview.setObjectName(u"preview")
        self.preview.setReadOnly(True)

        self.verticalLayout.addWidget(self.preview)

        self.show_finished_checkbox = QCheckBox(MailOutboxDialog)
        self.show_finished_checkbox.setObjectName(u"show_finished_checkbox")

        self.verticalLayout.addWidget(self.show_finished_checkbox)

        self.progress_bar = QProgressBar(MailOutboxDialog)
        self.progress_bar.setObjectName(u"progress_bar")

        self.verticalLayout.addWidget(self.progress_bar)

        self.status_label = QLabel(MailOutboxDialog)
        self.status_label.setObjectName(u"status_label")
        self.status_label.setWordWrap(True)

        self.verticalLayout.addWidget(self.status_label)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.send_button = QPushButton(MailOutboxDialog)
        self.send_button.setObjectName(u"send_button")

        self.buttonLayout.addWidget(self.send_button)

        self.test_button = QPushButton(MailOutboxDialog)
        self.test_button.setObjectName(u"test_button")

        self.buttonLayout.addWidget(self.test_button)

        self.handled_button = QPushButton(MailOutboxDialog)
        self.handled_button.setObjectName(u"handled_button")

        self.buttonLayout.addWidget(self.handled_button)

        self.discard_button = QPushButton(MailOutboxDialog)
        self.discard_button.setObjectName(u"discard_button")

        self.buttonLayout.addWidget(self.discard_button)

        self.buttonSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.buttonSpacer)

        self.stop_button = QPushButton(MailOutboxDialog)
        self.stop_button.setObjectName(u"stop_button")

        self.buttonLayout.addWidget(self.stop_button)

        self.close_button = QPushButton(MailOutboxDialog)
        self.close_button.setObjectName(u"close_button")

        self.buttonLayout.addWidget(self.close_button)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(MailOutboxDialog)
    # setupUi

    def retranslateUi(self, MailOutboxDialog):
        MailOutboxDialog.setWindowTitle(QCoreApplication.translate("MailOutboxDialog", u"Mail outbox", None))
        self.show_finished_checkbox.setText(QCoreApplication.translate("MailOutboxDialog", u"Show finished mails", None))
        self.send_button.setText(QCoreApplication.translate("MailOutboxDialog", u"Send selected", None))
        self.test_button.setText(QCoreApplication.translate("MailOutboxDialog", u"Send a test copy to the sender", None))
        self.handled_button.setText(QCoreApplication.translate("MailOutboxDialog", u"Mark as handled", None))
        self.discard_button.setText(QCoreApplication.translate("MailOutboxDialog", u"Discard", None))
        self.stop_button.setText(QCoreApplication.translate("MailOutboxDialog", u"Stop sending", None))
        self.close_button.setText(QCoreApplication.translate("MailOutboxDialog", u"Close", None))
    # retranslateUi

