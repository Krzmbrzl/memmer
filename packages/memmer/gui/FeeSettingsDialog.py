# This file is part of memmer. Use of this source code is
# governed by a BSD-style license that can be found in the
# LICENSE file at the root of the source tree or at
# <https://github.com/Krzmbrzl/memmer/blob/main/LICENSE>.

from .compiled_ui_files.ui_FeeSettingsDialog import Ui_FeeSettingsDialog

from typing import Dict

from decimal import Decimal

from PySide6.QtWidgets import QDoubleSpinBox, QMessageBox
from sqlalchemy import select

from memmer import (
    AdmissionFeeKey,
    BasicFeeAdultsKey,
    BasicFeeYouthsKey,
    BasicFeeTrainersKey,
    HourlyFeeKey,
)
from memmer.gui import MemmerDialog
from memmer.orm import FixedCost
from memmer.utils import atomic


class FeeSettingsDialog(MemmerDialog, Ui_FeeSettingsDialog):
    """Edits the fixed costs that apply to the whole club"""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setupUi(self)

        self.__inputs: Dict[str, QDoubleSpinBox] = {
            AdmissionFeeKey: self.admission_fee_edit,
            BasicFeeAdultsKey: self.adult_fee_edit,
            BasicFeeYouthsKey: self.youth_fee_edit,
            BasicFeeTrainersKey: self.trainer_fee_edit,
            HourlyFeeKey: self.hourly_fee_edit,
        }

        self.__connect_signals()

        self.__init_state()

    def __connect_signals(self):
        self.cancel_button.clicked.connect(self.reject)
        self.save_button.clicked.connect(self.__save_triggered)

    def __init_state(self):
        def load(sql_session):
            assert sql_session is not None
            return {
                cost.name: cost.cost for cost in sql_session.scalars(select(FixedCost))
            }

        self.__stored: Dict[str, Decimal] = self.db().run_sync(load)

        for key, edit in self.__inputs.items():
            edit.setValue(float(self.__stored.get(key, 0)))

    def __changed_costs(self) -> Dict[str, Decimal]:
        changed: Dict[str, Decimal] = {}
        for key, edit in self.__inputs.items():
            cost = Decimal(f"{edit.value():.2f}")
            stored = self.__stored.get(key)

            # Without an admission fee, new members aren't charged one at all,
            # which is better than a fee of zero
            unused = key == AdmissionFeeKey and stored is None and cost == 0

            if cost != stored and not unused:
                changed[key] = cost

        return changed

    def __save_triggered(self):
        changed = self.__changed_costs()

        if not changed:
            self.reject()
            return

        def save(sql_session):
            assert sql_session is not None
            with atomic(sql_session):
                for name, cost in changed.items():
                    stored = sql_session.scalars(
                        select(FixedCost).where(FixedCost.name == name)
                    ).one_or_none()

                    if stored is None:
                        sql_session.add(FixedCost(name=name, cost=cost))
                    else:
                        stored.cost = cost

                sql_session.flush()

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
