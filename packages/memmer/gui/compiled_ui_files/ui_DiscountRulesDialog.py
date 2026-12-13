# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'DiscountRulesDialog.ui'
##
## Created by: Qt User Interface Compiler version 6.11.2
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
from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QHeaderView,
    QPushButton, QSizePolicy, QSpacerItem, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget)

class Ui_DiscountRulesDialog(object):
    def setupUi(self, DiscountRulesDialog):
        if not DiscountRulesDialog.objectName():
            DiscountRulesDialog.setObjectName(u"DiscountRulesDialog")
        DiscountRulesDialog.resize(900, 600)
        self.main_layout = QVBoxLayout(DiscountRulesDialog)
        self.main_layout.setObjectName(u"main_layout")
        self.rules_tree = QTreeWidget(DiscountRulesDialog)
        self.rules_tree.setObjectName(u"rules_tree")
        self.rules_tree.setRootIsDecorated(False)
        self.rules_tree.header().setStretchLastSection(False)

        self.main_layout.addWidget(self.rules_tree)

        self.edit_layout = QHBoxLayout()
        self.edit_layout.setObjectName(u"edit_layout")
        self.add_button = QPushButton(DiscountRulesDialog)
        self.add_button.setObjectName(u"add_button")

        self.edit_layout.addWidget(self.add_button)

        self.edit_button = QPushButton(DiscountRulesDialog)
        self.edit_button.setObjectName(u"edit_button")

        self.edit_layout.addWidget(self.edit_button)

        self.duplicate_button = QPushButton(DiscountRulesDialog)
        self.duplicate_button.setObjectName(u"duplicate_button")

        self.edit_layout.addWidget(self.duplicate_button)

        self.remove_button = QPushButton(DiscountRulesDialog)
        self.remove_button.setObjectName(u"remove_button")

        self.edit_layout.addWidget(self.remove_button)

        self.edit_spacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.edit_layout.addItem(self.edit_spacer)


        self.main_layout.addLayout(self.edit_layout)

        self.button_layout = QHBoxLayout()
        self.button_layout.setObjectName(u"button_layout")
        self.button_spacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.button_layout.addItem(self.button_spacer)

        self.cancel_button = QPushButton(DiscountRulesDialog)
        self.cancel_button.setObjectName(u"cancel_button")

        self.button_layout.addWidget(self.cancel_button)

        self.save_button = QPushButton(DiscountRulesDialog)
        self.save_button.setObjectName(u"save_button")

        self.button_layout.addWidget(self.save_button)


        self.main_layout.addLayout(self.button_layout)


        self.retranslateUi(DiscountRulesDialog)
    # setupUi

    def retranslateUi(self, DiscountRulesDialog):
        DiscountRulesDialog.setWindowTitle(QCoreApplication.translate("DiscountRulesDialog", u"Discounts", None))
        ___qtreewidgetitem = self.rules_tree.headerItem()
        ___qtreewidgetitem.setText(5, QCoreApplication.translate("DiscountRulesDialog", u"Conditions", None))
        ___qtreewidgetitem.setText(4, QCoreApplication.translate("DiscountRulesDialog", u"Applies to", None))
        ___qtreewidgetitem.setText(3, QCoreApplication.translate("DiscountRulesDialog", u"Counted along", None))
        ___qtreewidgetitem.setText(2, QCoreApplication.translate("DiscountRulesDialog", u"Percentages", None))
        ___qtreewidgetitem.setText(1, QCoreApplication.translate("DiscountRulesDialog", u"Group", None))
        ___qtreewidgetitem.setText(0, QCoreApplication.translate("DiscountRulesDialog", u"Name", None))
        self.add_button.setText(QCoreApplication.translate("DiscountRulesDialog", u"Add\u2026", None))
        self.edit_button.setText(QCoreApplication.translate("DiscountRulesDialog", u"Edit\u2026", None))
        self.duplicate_button.setText(QCoreApplication.translate("DiscountRulesDialog", u"Duplicate", None))
        self.remove_button.setText(QCoreApplication.translate("DiscountRulesDialog", u"Delete", None))
        self.cancel_button.setText(QCoreApplication.translate("DiscountRulesDialog", u"Cancel", None))
        self.save_button.setText(QCoreApplication.translate("DiscountRulesDialog", u"Save", None))
    # retranslateUi

