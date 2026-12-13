# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'DiscountRuleDialog.ui'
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
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
    QFormLayout, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QSizePolicy, QSpacerItem,
    QSpinBox, QVBoxLayout, QWidget)

class Ui_DiscountRuleDialog(object):
    def setupUi(self, DiscountRuleDialog):
        if not DiscountRuleDialog.objectName():
            DiscountRuleDialog.setObjectName(u"DiscountRuleDialog")
        DiscountRuleDialog.resize(500, 650)
        self.main_layout = QVBoxLayout(DiscountRuleDialog)
        self.main_layout.setObjectName(u"main_layout")
        self.general_form = QFormLayout()
        self.general_form.setObjectName(u"general_form")
        self.name_label = QLabel(DiscountRuleDialog)
        self.name_label.setObjectName(u"name_label")

        self.general_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.name_label)

        self.name_edit = QLineEdit(DiscountRuleDialog)
        self.name_edit.setObjectName(u"name_edit")

        self.general_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.name_edit)

        self.group_label = QLabel(DiscountRuleDialog)
        self.group_label.setObjectName(u"group_label")

        self.general_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.group_label)

        self.group_combo = QComboBox(DiscountRuleDialog)
        self.group_combo.setObjectName(u"group_combo")
        self.group_combo.setEditable(True)

        self.general_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.group_combo)

        self.group_hint_label = QLabel(DiscountRuleDialog)
        self.group_hint_label.setObjectName(u"group_hint_label")
        self.group_hint_label.setWordWrap(True)

        self.general_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.group_hint_label)


        self.main_layout.addLayout(self.general_form)

        self.applies_group = QGroupBox(DiscountRuleDialog)
        self.applies_group.setObjectName(u"applies_group")
        self.applies_layout = QHBoxLayout(self.applies_group)
        self.applies_layout.setObjectName(u"applies_layout")
        self.base_fee_checkbox = QCheckBox(self.applies_group)
        self.base_fee_checkbox.setObjectName(u"base_fee_checkbox")

        self.applies_layout.addWidget(self.base_fee_checkbox)

        self.fixed_sessions_checkbox = QCheckBox(self.applies_group)
        self.fixed_sessions_checkbox.setObjectName(u"fixed_sessions_checkbox")

        self.applies_layout.addWidget(self.fixed_sessions_checkbox)

        self.hourly_sessions_checkbox = QCheckBox(self.applies_group)
        self.hourly_sessions_checkbox.setObjectName(u"hourly_sessions_checkbox")

        self.applies_layout.addWidget(self.hourly_sessions_checkbox)


        self.main_layout.addWidget(self.applies_group)

        self.share_group = QGroupBox(DiscountRuleDialog)
        self.share_group.setObjectName(u"share_group")
        self.share_form = QFormLayout(self.share_group)
        self.share_form.setObjectName(u"share_form")
        self.rank_label = QLabel(self.share_group)
        self.rank_label.setObjectName(u"rank_label")

        self.share_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.rank_label)

        self.rank_combo = QComboBox(self.share_group)
        self.rank_combo.addItem("")
        self.rank_combo.addItem("")
        self.rank_combo.addItem("")
        self.rank_combo.addItem("")
        self.rank_combo.setObjectName(u"rank_combo")

        self.share_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.rank_combo)

        self.percentages_label = QLabel(self.share_group)
        self.percentages_label.setObjectName(u"percentages_label")

        self.share_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.percentages_label)

        self.percentages_edit = QLineEdit(self.share_group)
        self.percentages_edit.setObjectName(u"percentages_edit")

        self.share_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.percentages_edit)

        self.percentages_hint_label = QLabel(self.share_group)
        self.percentages_hint_label.setObjectName(u"percentages_hint_label")
        self.percentages_hint_label.setWordWrap(True)

        self.share_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.percentages_hint_label)


        self.main_layout.addWidget(self.share_group)

        self.conditions_group = QGroupBox(DiscountRuleDialog)
        self.conditions_group.setObjectName(u"conditions_group")
        self.conditions_form = QFormLayout(self.conditions_group)
        self.conditions_form.setObjectName(u"conditions_form")
        self.min_age_label = QLabel(self.conditions_group)
        self.min_age_label.setObjectName(u"min_age_label")

        self.conditions_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.min_age_label)

        self.min_age_spin = QSpinBox(self.conditions_group)
        self.min_age_spin.setObjectName(u"min_age_spin")
        self.min_age_spin.setMinimum(-1)
        self.min_age_spin.setMaximum(150)
        self.min_age_spin.setValue(-1)

        self.conditions_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.min_age_spin)

        self.max_age_label = QLabel(self.conditions_group)
        self.max_age_label.setObjectName(u"max_age_label")

        self.conditions_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.max_age_label)

        self.max_age_spin = QSpinBox(self.conditions_group)
        self.max_age_spin.setObjectName(u"max_age_spin")
        self.max_age_spin.setMinimum(-1)
        self.max_age_spin.setMaximum(150)
        self.max_age_spin.setValue(-1)

        self.conditions_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.max_age_spin)

        self.membership_label = QLabel(self.conditions_group)
        self.membership_label.setObjectName(u"membership_label")

        self.conditions_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.membership_label)

        self.membership_years_spin = QSpinBox(self.conditions_group)
        self.membership_years_spin.setObjectName(u"membership_years_spin")
        self.membership_years_spin.setMinimum(-1)
        self.membership_years_spin.setMaximum(150)
        self.membership_years_spin.setValue(-1)

        self.conditions_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.membership_years_spin)

        self.trainer_label = QLabel(self.conditions_group)
        self.trainer_label.setObjectName(u"trainer_label")

        self.conditions_form.setWidget(3, QFormLayout.ItemRole.LabelRole, self.trainer_label)

        self.trainer_combo = QComboBox(self.conditions_group)
        self.trainer_combo.addItem("")
        self.trainer_combo.addItem("")
        self.trainer_combo.addItem("")
        self.trainer_combo.setObjectName(u"trainer_combo")

        self.conditions_form.setWidget(3, QFormLayout.ItemRole.FieldRole, self.trainer_combo)

        self.honorary_label = QLabel(self.conditions_group)
        self.honorary_label.setObjectName(u"honorary_label")

        self.conditions_form.setWidget(4, QFormLayout.ItemRole.LabelRole, self.honorary_label)

        self.honorary_combo = QComboBox(self.conditions_group)
        self.honorary_combo.addItem("")
        self.honorary_combo.addItem("")
        self.honorary_combo.addItem("")
        self.honorary_combo.setObjectName(u"honorary_combo")

        self.conditions_form.setWidget(4, QFormLayout.ItemRole.FieldRole, self.honorary_combo)

        self.assigned_checkbox = QCheckBox(self.conditions_group)
        self.assigned_checkbox.setObjectName(u"assigned_checkbox")

        self.conditions_form.setWidget(5, QFormLayout.ItemRole.FieldRole, self.assigned_checkbox)


        self.main_layout.addWidget(self.conditions_group)

        self.family_group = QGroupBox(DiscountRuleDialog)
        self.family_group.setObjectName(u"family_group")
        self.family_form = QFormLayout(self.family_group)
        self.family_form.setObjectName(u"family_form")
        self.min_children_label = QLabel(self.family_group)
        self.min_children_label.setObjectName(u"min_children_label")

        self.family_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.min_children_label)

        self.min_children_spin = QSpinBox(self.family_group)
        self.min_children_spin.setObjectName(u"min_children_spin")
        self.min_children_spin.setMinimum(-1)
        self.min_children_spin.setMaximum(150)
        self.min_children_spin.setValue(-1)

        self.family_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.min_children_spin)

        self.min_adults_label = QLabel(self.family_group)
        self.min_adults_label.setObjectName(u"min_adults_label")

        self.family_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.min_adults_label)

        self.min_adults_spin = QSpinBox(self.family_group)
        self.min_adults_spin.setObjectName(u"min_adults_spin")
        self.min_adults_spin.setMinimum(-1)
        self.min_adults_spin.setMaximum(150)
        self.min_adults_spin.setValue(-1)

        self.family_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.min_adults_spin)

        self.max_adults_label = QLabel(self.family_group)
        self.max_adults_label.setObjectName(u"max_adults_label")

        self.family_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.max_adults_label)

        self.max_adults_spin = QSpinBox(self.family_group)
        self.max_adults_spin.setObjectName(u"max_adults_spin")
        self.max_adults_spin.setMinimum(-1)
        self.max_adults_spin.setMaximum(150)
        self.max_adults_spin.setValue(-1)

        self.family_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.max_adults_spin)

        self.ranked_adults_label = QLabel(self.family_group)
        self.ranked_adults_label.setObjectName(u"ranked_adults_label")

        self.family_form.setWidget(3, QFormLayout.ItemRole.LabelRole, self.ranked_adults_label)

        self.ranked_adults_spin = QSpinBox(self.family_group)
        self.ranked_adults_spin.setObjectName(u"ranked_adults_spin")
        self.ranked_adults_spin.setMinimum(-1)
        self.ranked_adults_spin.setMaximum(150)
        self.ranked_adults_spin.setValue(-1)

        self.family_form.setWidget(3, QFormLayout.ItemRole.FieldRole, self.ranked_adults_spin)


        self.main_layout.addWidget(self.family_group)

        self.button_layout = QHBoxLayout()
        self.button_layout.setObjectName(u"button_layout")
        self.button_spacer = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.button_layout.addItem(self.button_spacer)

        self.cancel_button = QPushButton(DiscountRuleDialog)
        self.cancel_button.setObjectName(u"cancel_button")

        self.button_layout.addWidget(self.cancel_button)

        self.ok_button = QPushButton(DiscountRuleDialog)
        self.ok_button.setObjectName(u"ok_button")

        self.button_layout.addWidget(self.ok_button)


        self.main_layout.addLayout(self.button_layout)


        self.retranslateUi(DiscountRuleDialog)
    # setupUi

    def retranslateUi(self, DiscountRuleDialog):
        DiscountRuleDialog.setWindowTitle(QCoreApplication.translate("DiscountRuleDialog", u"Discount rule", None))
        self.name_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Name", None))
        self.group_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Group", None))
        self.group_hint_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Of the rules in one group, only the cheapest applies. Discounts of different groups are combined.", None))
        self.applies_group.setTitle(QCoreApplication.translate("DiscountRuleDialog", u"Applies to", None))
        self.base_fee_checkbox.setText(QCoreApplication.translate("DiscountRuleDialog", u"Base fee", None))
        self.fixed_sessions_checkbox.setText(QCoreApplication.translate("DiscountRuleDialog", u"Fixed-fee sessions", None))
        self.hourly_sessions_checkbox.setText(QCoreApplication.translate("DiscountRuleDialog", u"Hourly sessions", None))
        self.share_group.setTitle(QCoreApplication.translate("DiscountRuleDialog", u"Discount", None))
        self.rank_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Count along", None))
        self.rank_combo.setItemText(0, QCoreApplication.translate("DiscountRuleDialog", u"Nothing (flat percentage)", None))
        self.rank_combo.setItemText(1, QCoreApplication.translate("DiscountRuleDialog", u"The member's sessions", None))
        self.rank_combo.setItemText(2, QCoreApplication.translate("DiscountRuleDialog", u"The member's weekly hours", None))
        self.rank_combo.setItemText(3, QCoreApplication.translate("DiscountRuleDialog", u"The family members", None))

        self.percentages_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Percentages to pay", None))
        self.percentages_hint_label.setText("")
        self.conditions_group.setTitle(QCoreApplication.translate("DiscountRuleDialog", u"Only for members who", None))
        self.min_age_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"are at least (years old)", None))
        self.min_age_spin.setSpecialValueText(QCoreApplication.translate("DiscountRuleDialog", u"Any", None))
        self.max_age_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"are at most (years old)", None))
        self.max_age_spin.setSpecialValueText(QCoreApplication.translate("DiscountRuleDialog", u"Any", None))
        self.membership_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"are members for at least (years)", None))
        self.membership_years_spin.setSpecialValueText(QCoreApplication.translate("DiscountRuleDialog", u"Any", None))
        self.trainer_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"are trainers", None))
        self.trainer_combo.setItemText(0, QCoreApplication.translate("DiscountRuleDialog", u"Doesn't matter", None))
        self.trainer_combo.setItemText(1, QCoreApplication.translate("DiscountRuleDialog", u"Yes", None))
        self.trainer_combo.setItemText(2, QCoreApplication.translate("DiscountRuleDialog", u"No", None))

        self.honorary_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"are honorary members", None))
        self.honorary_combo.setItemText(0, QCoreApplication.translate("DiscountRuleDialog", u"Doesn't matter", None))
        self.honorary_combo.setItemText(1, QCoreApplication.translate("DiscountRuleDialog", u"Yes", None))
        self.honorary_combo.setItemText(2, QCoreApplication.translate("DiscountRuleDialog", u"No", None))

        self.assigned_checkbox.setText(QCoreApplication.translate("DiscountRuleDialog", u"have been assigned this discount", None))
        self.family_group.setTitle(QCoreApplication.translate("DiscountRuleDialog", u"Family", None))
        self.min_children_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Minimum number of children", None))
        self.min_children_spin.setSpecialValueText(QCoreApplication.translate("DiscountRuleDialog", u"Any", None))
        self.min_adults_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Minimum number of adults", None))
        self.min_adults_spin.setSpecialValueText(QCoreApplication.translate("DiscountRuleDialog", u"Any", None))
        self.max_adults_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Maximum number of adults", None))
        self.max_adults_spin.setSpecialValueText(QCoreApplication.translate("DiscountRuleDialog", u"Any", None))
        self.ranked_adults_label.setText(QCoreApplication.translate("DiscountRuleDialog", u"Adults taking part in the ranking", None))
        self.ranked_adults_spin.setSpecialValueText(QCoreApplication.translate("DiscountRuleDialog", u"All", None))
        self.cancel_button.setText(QCoreApplication.translate("DiscountRuleDialog", u"Cancel", None))
        self.ok_button.setText(QCoreApplication.translate("DiscountRuleDialog", u"OK", None))
    # retranslateUi

