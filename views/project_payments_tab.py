# views/project_payments_tab.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableView,
                              QPushButton, QLabel, QHeaderView, QMessageBox,
                              QDialog, QFormLayout, QLineEdit, QSpinBox,
                              QDateEdit, QTextEdit, QComboBox, QDoubleSpinBox)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QDate
from PyQt6.QtGui import QColor, QBrush
from sqlalchemy.orm import Session

from models import Project, ProjectPayment

from widgets.nullable_date_edit import NullableDateEdit


class PaymentsTableModel(QAbstractTableModel):
    HEADERS = ["ID", "Платёж", "Условие", "Сумма (₽)", "Плановая дата",
               "Факт", "Получено (₽)", "Остаток (₽)", "Просрочка", "Статус"]

    def __init__(self, project: Project):
        super().__init__()
        self.project = project

    @property
    def payments(self):
        return self.project.payments

    def rowCount(self, parent=QModelIndex()):
        return len(self.payments)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        pay = self.payments[index.row()]
        col = index.column()

        def fmt_money(v):
            return f"{v:,.0f}".replace(",", " ") if v else "—"

        def fmt_date(d):
            return d.strftime("%d.%m.%Y") if d else "—"

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0: return pay.payment_id or "—"
            if col == 1: return pay.name
            if col == 2: return pay.condition or "—"
            if col == 3: return fmt_money(pay.amount)
            if col == 4: return fmt_date(pay.planned_date)
            if col == 5: return fmt_date(pay.fact_date)
            if col == 6: return fmt_money(pay.received)
            if col == 7: return fmt_money(pay.remaining)
            if col == 8: return f"{pay.overdue_days} дн." if pay.overdue_days else "—"
            if col == 9: return pay.status or "—"

        if role == Qt.ItemDataRole.BackgroundRole:
            color = pay.health_color
            color_value = color.value if hasattr(color, "value") else color
            if color_value == "🔴":
                return QBrush(QColor(255, 200, 200))
            elif color_value == "🟡":
                return QBrush(QColor(255, 245, 200))
        return None


class PaymentDialog(QDialog):
    def __init__(self, parent=None, payment: ProjectPayment = None):
        super().__init__(parent)
        self.payment = payment
        self.setWindowTitle("Новый платёж" if not payment else "Редактирование платежа")
        self.setMinimumWidth(600)
        self._init_ui()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.edt_payment_id = QLineEdit()
        self.edt_payment_id.setPlaceholderText("PAY-01")

        self.edt_name = QLineEdit()
        self.edt_name.setPlaceholderText("Аванс 30%")

        self.edt_condition = QTextEdit()
        self.edt_condition.setMaximumHeight(80)
        self.edt_condition.setPlaceholderText("Условие платежа из договора")

        self.spn_amount = QDoubleSpinBox()
        self.spn_amount.setRange(0, 10_000_000_000)
        self.spn_amount.setDecimals(2)
        self.spn_amount.setSuffix(" ₽")

        self.dt_planned = NullableDateEdit()
        self.dt_forecast = NullableDateEdit()
        self.dt_fact = NullableDateEdit()

        self.spn_received = QDoubleSpinBox()
        self.spn_received.setRange(0, 10_000_000_000)
        self.spn_received.setDecimals(2)
        self.spn_received.setSuffix(" ₽")

        self.cmb_status = QComboBox()
        self.cmb_status.setEditable(True)
        self.cmb_status.addItems(["Не оплачен", "Оплачен", "Частично оплачен", "Просрочен", "Нет даты"])

        self.edt_responsible = QLineEdit()
        self.edt_next_action = QTextEdit()
        self.edt_next_action.setMaximumHeight(80)

        layout.addRow("ID платежа:", self.edt_payment_id)
        layout.addRow("Название:", self.edt_name)
        layout.addRow("Условие:", self.edt_condition)
        layout.addRow("Сумма:", self.spn_amount)
        layout.addRow("Плановая дата:", self.dt_planned)
        layout.addRow("Прогноз:", self.dt_forecast)
        layout.addRow("Факт оплаты:", self.dt_fact)
        layout.addRow("Получено:", self.spn_received)
        layout.addRow("Статус:", self.cmb_status)
        layout.addRow("Ответственный:", self.edt_responsible)
        layout.addRow("Следующее действие:", self.edt_next_action)

        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Сохранить")
        self.btn_cancel = QPushButton("Отмена")
        self.btn_save.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_cancel)
        layout.addRow(btn_layout)

        if self.payment:
            self.edt_payment_id.setText(self.payment.payment_id or "")
            self.edt_name.setText(self.payment.name or "")
            self.edt_condition.setPlainText(self.payment.condition or "")
            self.spn_amount.setValue(self.payment.amount or 0)
            if self.payment:
                self.edt_payment_id.setText(self.payment.payment_id or "")
                self.edt_name.setText(self.payment.name or "")
                self.edt_condition.setPlainText(self.payment.condition or "")
                self.spn_amount.setValue(self.payment.amount or 0)

                # Даты
                if self.payment.planned_date:
                    self.dt_planned.setDate(
                        QDate(
                            self.payment.planned_date.year,
                            self.payment.planned_date.month,
                            self.payment.planned_date.day
                        )
                    )

                if self.payment.forecast_date:
                    self.dt_forecast.setDate(
                        QDate(
                            self.payment.forecast_date.year,
                            self.payment.forecast_date.month,
                            self.payment.forecast_date.day
                        )
                    )

                if self.payment.fact_date:
                    self.dt_fact.setDate(
                        QDate(
                            self.payment.fact_date.year,
                            self.payment.fact_date.month,
                            self.payment.fact_date.day
                        )
                    )

                self.spn_received.setValue(self.payment.received or 0)
            self.spn_received.setValue(self.payment.received or 0)
            idx = self.cmb_status.findText(self.payment.status or "")
            if idx >= 0:
                self.cmb_status.setCurrentIndex(idx)
            else:
                self.cmb_status.setEditText(self.payment.status or "")
            self.edt_responsible.setText(self.payment.responsible or "")
            self.edt_next_action.setPlainText(self.payment.next_action or "")


class ProjectPaymentsTab(QWidget):
    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        header = QLabel("<h3>💳 Платежи и договорные события</h3>")
        layout.addWidget(header)

        # Итоги
        self.lbl_totals = QLabel()
        self.lbl_totals.setStyleSheet("""
            font-size: 14px; font-weight: bold; padding: 10px;
            background-color: #ecf0f1; border-radius: 5px;
        """)
        self._update_totals()
        layout.addWidget(self.lbl_totals)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить платёж")
        self.btn_add_template = QPushButton("📋 Шаблон")
        self.btn_edit = QPushButton("✏ Редактировать")
        self.btn_delete = QPushButton("🗑 Удалить")
        self.btn_refresh = QPushButton("🔄 Обновить")

        for btn in (self.btn_add, self.btn_add_template, self.btn_edit,
                    self.btn_delete, self.btn_refresh):
            btn.setStyleSheet("padding: 8px 14px;")

        self.btn_add.clicked.connect(self._add_payment)
        self.btn_add_template.clicked.connect(self._fill_from_template)
        self.btn_edit.clicked.connect(self._edit_payment)
        self.btn_delete.clicked.connect(self._delete_payment)
        self.btn_refresh.clicked.connect(self._reload)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_add_template)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.model = PaymentsTableModel(self.project)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("font-size: 12px;")
        self.table.doubleClicked.connect(self._edit_payment)
        layout.addWidget(self.table)

    def _update_totals(self):
        total_amount = sum(p.amount for p in self.project.payments)
        total_received = sum(p.received for p in self.project.payments)
        total_remaining = total_amount - total_received
        self.lbl_totals.setText(
            f"💰 Всего: {total_amount:,.0f} ₽ | ✅ Получено: {total_received:,.0f} ₽ | "
            f"⏳ Остаток: {total_remaining:,.0f} ₽".replace(",", " ")
        )

    def _reload(self):
        self.db.refresh(self.project)
        self.model.beginResetModel()
        self.model.endResetModel()
        self._update_totals()

    def _add_payment(self):
        dlg = PaymentDialog(self)
        if dlg.exec():
            pay = ProjectPayment(
                project_id=self.project.id,
                payment_id=dlg.edt_payment_id.text().strip(),
                name=dlg.edt_name.text().strip(),
                condition=dlg.edt_condition.toPlainText().strip(),
                amount=dlg.spn_amount.value(),
                planned_date=dlg.dt_planned.value(),
                forecast_date=dlg.dt_forecast.value(),
                fact_date=dlg.dt_fact.value(),
                received=dlg.spn_received.value(),
                status=dlg.cmb_status.currentText().strip(),
                responsible=dlg.edt_responsible.text().strip(),
                next_action=dlg.edt_next_action.toPlainText().strip(),
            )
            self.db.add(pay)
            self.db.commit()
            self._reload()

    def _edit_payment(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "Внимание", "Выберите платёж")
            return
        pay = self.model.payments[rows[0].row()]
        dlg = PaymentDialog(self, pay)
        if dlg.exec():
            pay.payment_id = dlg.edt_payment_id.text().strip()
            pay.name = dlg.edt_name.text().strip()
            pay.condition = dlg.edt_condition.toPlainText().strip()
            pay.amount = dlg.spn_amount.value()
            pay.planned_date = dlg.dt_planned.value()
            pay.forecast_date = dlg.dt_forecast.value()
            pay.fact_date = dlg.dt_fact.value()
            pay.received = dlg.spn_received.value()
            pay.status = dlg.cmb_status.currentText().strip()
            pay.responsible = dlg.edt_responsible.text().strip()
            pay.next_action = dlg.edt_next_action.toPlainText().strip()
            self.db.commit()
            self._reload()

    def _delete_payment(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        pay = self.model.payments[rows[0].row()]
        reply = QMessageBox.question(self, "Подтверждение",
                                      f"Удалить платёж '{pay.name}'?")
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete(pay)
            self.db.commit()
            self._reload()

    def _fill_from_template(self):
        """Заполняет платежи из шаблона 'Первый завод' из Паспорта."""
        if self.project.payments:
            reply = QMessageBox.question(
                self, "Подтверждение",
                "В проекте уже есть платежи. Заменить их шаблонными?"
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        for pay in list(self.project.payments):
            self.db.delete(pay)
        self.db.commit()

        from datetime import datetime
        template = [
            ("PAY-01", "Аванс 30%", "не позднее 31.03.2026", 111044400,
             "31.03.2026", "31.03.2026", 111044400, "Оплачен"),
            ("PAY-02", "Аванс 20%", "в течение 30 к.д. с даты предоставления БГ", 74029600,
             "31.03.2026", "31.03.2026", 74029600, "Оплачен"),
            ("PAY-03", "Оплата 40%", "по факту готовности к отгрузке (УПД/ТОРГ-12)", 148059200,
             None, None, 0, "Нет даты"),
            ("PAY-04", "Оплата 10%", "в течение 30 к.д. с даты предоставления гарантийной БГ", 37014800,
             None, None, 0, "Нет даты"),
        ]

        for pay_id, name, condition, amount, plan_str, fact_str, received, status in template:
            pay = ProjectPayment(
                project_id=self.project.id,
                payment_id=pay_id,
                name=name,
                condition=condition,
                amount=amount,
                planned_date=datetime.strptime(plan_str, "%d.%m.%Y").date() if plan_str else None,
                fact_date=datetime.strptime(fact_str, "%d.%m.%Y").date() if fact_str else None,
                received=received,
                status=status,
            )
            self.db.add(pay)

        self.db.commit()
        self._reload()
        QMessageBox.information(self, "Готово", "Добавлено 4 платежа из шаблона")