# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'FeeSettingsDialog.ui'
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
from PySide6.QtWidgets import (QApplication, QDialog, QDoubleSpinBox, QFormLayout,
    QHBoxLayout, QLabel, QPushButton, QSizePolicy,
    QSpacerItem, QVBoxLayout, QWidget)

class Ui_FeeSettingsDialog(object):
    def setupUi(self, FeeSettingsDialog):
        if not FeeSettingsDialog.objectName():
            FeeSettingsDialog.setObjectName(u"FeeSettingsDialog")
        FeeSettingsDialog.resize(420, 240)
        self.verticalLayout = QVBoxLayout(FeeSettingsDialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.formLayout = QFormLayout()
        self.formLayout.setObjectName(u"formLayout")
        self.admission_fee_label = QLabel(FeeSettingsDialog)
        self.admission_fee_label.setObjectName(u"admission_fee_label")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.LabelRole, self.admission_fee_label)

        self.admission_fee_edit = QDoubleSpinBox(FeeSettingsDialog)
        self.admission_fee_edit.setObjectName(u"admission_fee_edit")
        self.admission_fee_edit.setMaximum(99999.990000000005239)

        self.formLayout.setWidget(0, QFormLayout.ItemRole.FieldRole, self.admission_fee_edit)

        self.adult_fee_label = QLabel(FeeSettingsDialog)
        self.adult_fee_label.setObjectName(u"adult_fee_label")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.adult_fee_label)

        self.adult_fee_edit = QDoubleSpinBox(FeeSettingsDialog)
        self.adult_fee_edit.setObjectName(u"adult_fee_edit")
        self.adult_fee_edit.setMaximum(99999.990000000005239)

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.adult_fee_edit)

        self.youth_fee_label = QLabel(FeeSettingsDialog)
        self.youth_fee_label.setObjectName(u"youth_fee_label")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.youth_fee_label)

        self.youth_fee_edit = QDoubleSpinBox(FeeSettingsDialog)
        self.youth_fee_edit.setObjectName(u"youth_fee_edit")
        self.youth_fee_edit.setMaximum(99999.990000000005239)

        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.youth_fee_edit)

        self.trainer_fee_label = QLabel(FeeSettingsDialog)
        self.trainer_fee_label.setObjectName(u"trainer_fee_label")

        self.formLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.trainer_fee_label)

        self.trainer_fee_edit = QDoubleSpinBox(FeeSettingsDialog)
        self.trainer_fee_edit.setObjectName(u"trainer_fee_edit")
        self.trainer_fee_edit.setMaximum(99999.990000000005239)

        self.formLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.trainer_fee_edit)

        self.hourly_fee_label = QLabel(FeeSettingsDialog)
        self.hourly_fee_label.setObjectName(u"hourly_fee_label")

        self.formLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.hourly_fee_label)

        self.hourly_fee_edit = QDoubleSpinBox(FeeSettingsDialog)
        self.hourly_fee_edit.setObjectName(u"hourly_fee_edit")
        self.hourly_fee_edit.setMaximum(99999.990000000005239)

        self.formLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.hourly_fee_edit)


        self.verticalLayout.addLayout(self.formLayout)

        self.verticalSpacer = QSpacerItem(20, 10, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)

        self.cancel_button = QPushButton(FeeSettingsDialog)
        self.cancel_button.setObjectName(u"cancel_button")

        self.horizontalLayout.addWidget(self.cancel_button)

        self.save_button = QPushButton(FeeSettingsDialog)
        self.save_button.setObjectName(u"save_button")

        self.horizontalLayout.addWidget(self.save_button)


        self.verticalLayout.addLayout(self.horizontalLayout)


        self.retranslateUi(FeeSettingsDialog)

        self.save_button.setDefault(True)

    # setupUi

    def retranslateUi(self, FeeSettingsDialog):
        FeeSettingsDialog.setWindowTitle(QCoreApplication.translate("FeeSettingsDialog", u"Fee settings", None))
        self.admission_fee_label.setText(QCoreApplication.translate("FeeSettingsDialog", u"Admission fee", None))
        self.admission_fee_edit.setSuffix(QCoreApplication.translate("FeeSettingsDialog", u"\u20ac", None))
        self.adult_fee_label.setText(QCoreApplication.translate("FeeSettingsDialog", u"Basic fee (adults)", None))
        self.adult_fee_edit.setSuffix(QCoreApplication.translate("FeeSettingsDialog", u"\u20ac", None))
        self.youth_fee_label.setText(QCoreApplication.translate("FeeSettingsDialog", u"Basic fee (youths)", None))
        self.youth_fee_edit.setSuffix(QCoreApplication.translate("FeeSettingsDialog", u"\u20ac", None))
        self.trainer_fee_label.setText(QCoreApplication.translate("FeeSettingsDialog", u"Basic fee (trainers)", None))
        self.trainer_fee_edit.setSuffix(QCoreApplication.translate("FeeSettingsDialog", u"\u20ac", None))
        self.hourly_fee_label.setText(QCoreApplication.translate("FeeSettingsDialog", u"Hourly fee (per weekly hour and month)", None))
        self.hourly_fee_edit.setSuffix(QCoreApplication.translate("FeeSettingsDialog", u"\u20ac", None))
        self.cancel_button.setText(QCoreApplication.translate("FeeSettingsDialog", u"Cancel", None))
        self.save_button.setText(QCoreApplication.translate("FeeSettingsDialog", u"Save", None))
    # retranslateUi

