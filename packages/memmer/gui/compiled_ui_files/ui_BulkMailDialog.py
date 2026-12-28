# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'BulkMailDialog.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QPlainTextEdit, QPushButton, QSizePolicy,
    QSpacerItem, QTableView, QVBoxLayout, QWidget)

class Ui_BulkMailDialog(object):
    def setupUi(self, BulkMailDialog):
        if not BulkMailDialog.objectName():
            BulkMailDialog.setObjectName(u"BulkMailDialog")
        BulkMailDialog.resize(720, 720)
        self.verticalLayout = QVBoxLayout(BulkMailDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.selection_combo = QComboBox(BulkMailDialog)
        self.selection_combo.setObjectName(u"selection_combo")

        self.verticalLayout.addWidget(self.selection_combo)

        self.session_list = QListWidget(BulkMailDialog)
        self.session_list.setObjectName(u"session_list")

        self.verticalLayout.addWidget(self.session_list)

        self.filter_container = QWidget(BulkMailDialog)
        self.filter_container.setObjectName(u"filter_container")
        self.filter_layout = QVBoxLayout(self.filter_container)
        self.filter_layout.setObjectName(u"filter_layout")
        self.filter_layout.setContentsMargins(0, 0, 0, 0)

        self.verticalLayout.addWidget(self.filter_container)

        self.member_table = QTableView(BulkMailDialog)
        self.member_table.setObjectName(u"member_table")

        self.verticalLayout.addWidget(self.member_table)

        self.count_label = QLabel(BulkMailDialog)
        self.count_label.setObjectName(u"count_label")

        self.verticalLayout.addWidget(self.count_label)

        self.subject_edit = QLineEdit(BulkMailDialog)
        self.subject_edit.setObjectName(u"subject_edit")

        self.verticalLayout.addWidget(self.subject_edit)

        self.body_edit = QPlainTextEdit(BulkMailDialog)
        self.body_edit.setObjectName(u"body_edit")

        self.verticalLayout.addWidget(self.body_edit)

        self.placeholder_label = QLabel(BulkMailDialog)
        self.placeholder_label.setObjectName(u"placeholder_label")
        self.placeholder_label.setWordWrap(True)

        self.verticalLayout.addWidget(self.placeholder_label)

        self.buttonLayout = QHBoxLayout()
        self.buttonLayout.setObjectName(u"buttonLayout")
        self.buttonSpacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.buttonLayout.addItem(self.buttonSpacer)

        self.cancel_button = QPushButton(BulkMailDialog)
        self.cancel_button.setObjectName(u"cancel_button")

        self.buttonLayout.addWidget(self.cancel_button)

        self.queue_button = QPushButton(BulkMailDialog)
        self.queue_button.setObjectName(u"queue_button")

        self.buttonLayout.addWidget(self.queue_button)


        self.verticalLayout.addLayout(self.buttonLayout)


        self.retranslateUi(BulkMailDialog)
    # setupUi

    def retranslateUi(self, BulkMailDialog):
        BulkMailDialog.setWindowTitle(QCoreApplication.translate("BulkMailDialog", u"Bulk mail", None))
        self.subject_edit.setPlaceholderText(QCoreApplication.translate("BulkMailDialog", u"Subject", None))
        self.body_edit.setPlaceholderText(QCoreApplication.translate("BulkMailDialog", u"Message", None))
        self.cancel_button.setText(QCoreApplication.translate("BulkMailDialog", u"Cancel", None))
        self.queue_button.setText(QCoreApplication.translate("BulkMailDialog", u"Add to outbox", None))
    # retranslateUi

