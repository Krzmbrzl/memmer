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
from PySide6.QtWidgets import (QApplication, QCheckBox, QDateEdit, QDialog,
    QGroupBox, QHBoxLayout, QHeaderView, QLabel,
    QPushButton, QSizePolicy, QSpacerItem, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget)

class Ui_DiscountRulesDialog(object):
    def setupUi(self, DiscountRulesDialog):
        if not DiscountRulesDialog.objectName():
            DiscountRulesDialog.setObjectName(u"DiscountRulesDialog")
        DiscountRulesDialog.resize(950, 750)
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

        self.preview_group = QGroupBox(DiscountRulesDialog)
        self.preview_group.setObjectName(u"preview_group")
        self.preview_layout = QVBoxLayout(self.preview_group)
        self.preview_layout.setObjectName(u"preview_layout")
        self.date_layout = QHBoxLayout()
        self.date_layout.setObjectName(u"date_layout")
        self.date_label = QLabel(self.preview_group)
        self.date_label.setObjectName(u"date_label")

        self.date_layout.addWidget(self.date_label)

        self.date_edit = QDateEdit(self.preview_group)
        self.date_edit.setObjectName(u"date_edit")
        self.date_edit.setCalendarPopup(True)

        self.date_layout.addWidget(self.date_edit)

        self.date_spacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.date_layout.addItem(self.date_spacer)


        self.preview_layout.addLayout(self.date_layout)

        self.summary_label = QLabel(self.preview_group)
        self.summary_label.setObjectName(u"summary_label")
        self.summary_label.setWordWrap(True)

        self.preview_layout.addWidget(self.summary_label)

        self.show_discounted_checkbox = QCheckBox(self.preview_group)
        self.show_discounted_checkbox.setObjectName(u"show_discounted_checkbox")

        self.preview_layout.addWidget(self.show_discounted_checkbox)

        self.changes_tree = QTreeWidget(self.preview_group)
        self.changes_tree.setObjectName(u"changes_tree")
        self.changes_tree.setRootIsDecorated(False)
        self.changes_tree.header().setStretchLastSection(False)

        self.preview_layout.addWidget(self.changes_tree)


        self.main_layout.addWidget(self.preview_group)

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
        self.preview_group.setTitle(QCoreApplication.translate("DiscountRulesDialog", u"Effect of the changes", None))
        self.date_label.setText(QCoreApplication.translate("DiscountRulesDialog", u"Collection date", None))
        self.date_edit.setDisplayFormat(QCoreApplication.translate("DiscountRulesDialog", u"dd.MM.yyyy", None))
        self.summary_label.setText("")
        self.show_discounted_checkbox.setText(QCoreApplication.translate("DiscountRulesDialog", u"Also list unaffected members who get a discount", None))
        ___qtreewidgetitem1 = self.changes_tree.headerItem()
        ___qtreewidgetitem1.setText(7, QCoreApplication.translate("DiscountRulesDialog", u"In the collection", None))
        ___qtreewidgetitem1.setText(6, QCoreApplication.translate("DiscountRulesDialog", u"Discounts after", None))
        ___qtreewidgetitem1.setText(5, QCoreApplication.translate("DiscountRulesDialog", u"Discounts before", None))
        ___qtreewidgetitem1.setText(4, QCoreApplication.translate("DiscountRulesDialog", u"Difference", None))
        ___qtreewidgetitem1.setText(3, QCoreApplication.translate("DiscountRulesDialog", u"Fee after", None))
        ___qtreewidgetitem1.setText(2, QCoreApplication.translate("DiscountRulesDialog", u"Fee before", None))
        ___qtreewidgetitem1.setText(1, QCoreApplication.translate("DiscountRulesDialog", u"Without discounts", None))
        ___qtreewidgetitem1.setText(0, QCoreApplication.translate("DiscountRulesDialog", u"Member", None))
        self.cancel_button.setText(QCoreApplication.translate("DiscountRulesDialog", u"Cancel", None))
        self.save_button.setText(QCoreApplication.translate("DiscountRulesDialog", u"Save", None))
    # retranslateUi

