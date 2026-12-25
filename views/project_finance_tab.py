# views/project_finance_tab.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QFormLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QScrollArea
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor
from sqlalchemy.orm import Session

from models import Project, BudgetItem, Resource

from views.settings_view import get_settings


class ProjectFinanceTab(QWidget):
    """Вкладка «Финансы проекта» с авто-калькуляцией."""

    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db

        # Берём коэффициенты из настроек
        settings = get_settings()
        self.ESN_RATE = settings.get("esn_rate", 0.196)
        self.OVERHEAD_RATE = settings.get("overhead_rate", 2.50)
        self.PROFIT_RATE = settings.get("profit_rate", 21.0)
        self.VAT_RATE = settings.get("vat_rate", 0.22)

        self._init_ui()
        self._recalculate()

    def _init_ui(self):
        # Скроллируемая область
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        container = QWidget()
        layout = QVBoxLayout(container)

        # ===== РАЗДЕЛ 1: Основное оборудование (авто) =====
        equip_group = QGroupBox(
            "Раздел 1. Основное оборудование (авто из спецификации)"
        )
        equip_group.setStyleSheet(
            """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #3498db;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """
        )
        equip_layout = QVBoxLayout()

        self.lbl_equipment_total = QLabel("0 ₽")
        self.lbl_equipment_total.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #2c3e50;"
        )
        equip_layout.addWidget(QLabel("Стоимость основного оборудования:"))
        equip_layout.addWidget(self.lbl_equipment_total)

        note = QLabel(
            "<i>Данные автоматически подтягиваются из вкладки «Оборудование»</i>"
        )
        note.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        equip_layout.addWidget(note)

        equip_group.setLayout(equip_layout)
        layout.addWidget(equip_group)

        # ===== РАЗДЕЛ 2: Прочие затраты (ручной ввод) =====
        other_group = QGroupBox("Раздел 2. Прочие затраты")
        other_group.setStyleSheet(
            """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #27ae60;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """
        )
        other_layout = QVBoxLayout()

        # Таблица прочих затрат
        self.budget_table = QTableWidget()
        self.budget_table.setColumnCount(3)
        self.budget_table.setHorizontalHeaderLabels([
            "Категория",
            "Сумма (₽)",
            "Примечание"
        ])
        self.budget_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.budget_table.setMaximumHeight(250)
        other_layout.addWidget(self.budget_table)

        # Кнопки управления
        btn_layout = QHBoxLayout()
        self.btn_add_cost = QPushButton("➕ Добавить статью")
        self.btn_calc_labor = QPushButton("👥 Рассчитать труд (нормочасы × ставка)")
        self.btn_delete_cost = QPushButton("🗑 Удалить")

        for btn in (self.btn_add_cost, self.btn_calc_labor, self.btn_delete_cost):
            btn.setStyleSheet("padding: 8px 14px;")

        self.btn_add_cost.clicked.connect(self._add_budget_item)
        self.btn_calc_labor.clicked.connect(self._calc_labor_cost)
        self.btn_delete_cost.clicked.connect(self._delete_budget_item)

        btn_layout.addWidget(self.btn_add_cost)
        btn_layout.addWidget(self.btn_calc_labor)
        btn_layout.addWidget(self.btn_delete_cost)
        btn_layout.addStretch()
        other_layout.addLayout(btn_layout)

        self.lbl_other_total = QLabel("0 ₽")
        self.lbl_other_total.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #27ae60;"
        )
        other_layout.addWidget(QLabel("Итого прочие затраты:"))
        other_layout.addWidget(self.lbl_other_total)

        other_group.setLayout(other_layout)
        layout.addWidget(other_group)

        # ===== РАЗДЕЛ 3: Сводная калькуляция (по формулам из Excel) =====
        calc_group = QGroupBox(
            "Раздел 3. Сводная калькуляция (по формулам «Калькуляции Сочи»)"
        )
        calc_group.setStyleSheet(
            """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #e67e22;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """
        )
        calc_form = QFormLayout()

        self.lbl_materials = QLabel("0 ₽")
        self.lbl_labor = QLabel("0 ₽")
        self.lbl_esn = QLabel("0 ₽")
        self.lbl_overhead = QLabel("0 ₽")
        self.lbl_subcontract = QLabel("0 ₽")
        self.lbl_purchased = QLabel("0 ₽")
        self.lbl_cost_price = QLabel("0 ₽")
        self.lbl_cost_price.setStyleSheet("font-weight: bold;")

        self.lbl_profit = QLabel("0 ₽")
        self.lbl_profit.setStyleSheet("font-weight: bold; color: #27ae60;")

        self.lbl_no_vat = QLabel("0 ₽")
        self.lbl_no_vat.setStyleSheet("font-weight: bold; font-size: 14px;")

        self.lbl_vat = QLabel("0 ₽")
        self.lbl_vat.setStyleSheet("font-weight: bold;")

        self.lbl_with_vat = QLabel("0 ₽")
        self.lbl_with_vat.setStyleSheet(
            "font-weight: bold; font-size: 16px; color: #2c3e50;"
        )

        calc_form.addRow("Материалы (основное оборудование):", self.lbl_materials)
        calc_form.addRow("Зарплата основных рабочих:", self.lbl_labor)
        calc_form.addRow(f"ЕСН ({self.ESN_RATE * 100:.1f}%):", self.lbl_esn)
        calc_form.addRow(
            f"Накладные расходы ({self.OVERHEAD_RATE * 100:.0f}%):",
            self.lbl_overhead
        )
        calc_form.addRow("Субподряд:", self.lbl_subcontract)
        calc_form.addRow("Покупные изделия:", self.lbl_purchased)
        calc_form.addRow("────────────────────────────", QLabel(""))
        calc_form.addRow("<b>СЕБЕСТОИМОСТЬ:</b>", self.lbl_cost_price)
        calc_form.addRow(f"Прибыль ({self.PROFIT_RATE * 100:.0f}%):", self.lbl_profit)
        calc_form.addRow("────────────────────────────", QLabel(""))
        calc_form.addRow("<b>Стоимость без НДС:</b>", self.lbl_no_vat)
        calc_form.addRow(f"НДС ({self.VAT_RATE * 100:.0f}%):", self.lbl_vat)
        calc_form.addRow("<b>СТОИМОСТЬ С НДС:</b>", self.lbl_with_vat)

        calc_group.setLayout(calc_form)
        layout.addWidget(calc_group)

        # ===== РАЗДЕЛ 4: Маржа =====
        margin_group = QGroupBox("Раздел 4. Маржинальность")
        margin_group.setStyleSheet(
            """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #8e44ad;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """
        )
        margin_form = QFormLayout()

        self.edt_contract = QLineEdit()
        self.edt_contract.setPlaceholderText("Договорная сумма (с НДС)")
        self.edt_contract.textChanged.connect(self._recalculate)
        self.edt_contract.setStyleSheet("padding: 6px; font-size: 13px;")

        self.lbl_margin = QLabel("0 ₽")
        self.lbl_margin.setStyleSheet("font-size: 18px; font-weight: bold;")

        self.lbl_margin_percent = QLabel("0 %")
        self.lbl_margin_percent.setStyleSheet("font-size: 16px; font-weight: bold;")

        margin_form.addRow("Договорная сумма (с НДС, ₽):", self.edt_contract)
        margin_form.addRow("МАРЖА (прибыль проекта):", self.lbl_margin)
        margin_form.addRow("Рентабельность:", self.lbl_margin_percent)

        margin_group.setLayout(margin_form)
        layout.addWidget(margin_group)

        # Кнопка сохранения
        self.btn_save = QPushButton("💾 Пересчитать финансовые показатели")
        self.btn_save.setStyleSheet(
            """
            QPushButton {
                background-color: #2980b9; color: white;
                padding: 12px; font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background-color: #3498db; }
        """
        )
        self.btn_save.clicked.connect(self._recalculate)
        layout.addWidget(self.btn_save)

        layout.addStretch()

        scroll.setWidget(container)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # Заполняем договорную сумму из проекта
        self.edt_contract.setText(
            (
                f"{self.project.contract_sum:.2f}"
                if self.project.contract_sum is not None
                else ""
            )
        )

        self.edt_contract.setReadOnly(True)

        self.edt_contract.setToolTip(
            "Сумма берётся из реквизитов проекта"
        )

    def _format_money(self, value):
        """Форматирует число в денежный вид."""
        return f"{value:,.0f} ₽".replace(",", " ")

    def _load_budget_items(self):
        """Загружает статьи прочих затрат из БД."""
        self.budget_table.setRowCount(0)
        items = self.db.query(BudgetItem).filter(
            BudgetItem.project_id == self.project.id
        ).all()
        for item in items:
            row = self.budget_table.rowCount()
            self.budget_table.insertRow(row)
            self.budget_table.setItem(row, 0, QTableWidgetItem(item.category or ""))
            self.budget_table.setItem(
                row,
                1,
                QTableWidgetItem(f"{item.amount:,.0f}".replace(",", " "))
            )
            self.budget_table.setItem(row, 2, QTableWidgetItem(str(item.note) if item.note else ""))

    def _add_budget_item(self):
        """Добавляет новую статью затрат."""
        from PyQt6.QtWidgets import QInputDialog
        categories = [
            "Труд", "Командировки", "Субподряд", "Покупные изделия",
            "Накладные", "Прочее"
        ]
        category, ok = QInputDialog.getItem(
            self, "Категория",
            "Выберите категорию:", categories, 0, False
        )
        if not ok:
            return

        amount, ok = QInputDialog.getDouble(
            self, "Сумма", "Сумма (₽):",
            0, 0, 1000000000, 2
        )
        if not ok:
            return

        note, ok = QInputDialog.getText(self, "Примечание", "Примечание:")
        if not ok:
            note = ""

        item = BudgetItem(
            project_id=self.project.id,
            category=category,
            amount=amount,
            note=note
        )
        self.db.add(item)
        self.db.commit()
        self._load_budget_items()
        self._recalculate()

    def _delete_budget_item(self):
        row = self.budget_table.currentRow()
        if row < 0:
            return

        items = self.db.query(BudgetItem).filter(
            BudgetItem.project_id == self.project.id
        ).all()
        if row < len(items):
            self.db.delete(items[row])
            self.db.commit()
            self._load_budget_items()
            self._recalculate()

    def _calc_labor_cost(self):
        """Автоматически рассчитывает труд = сумма нормочасов × ставка."""
        total_labor = 0
        avg_rate = 1200  # Значение по умолчанию

        for eq_item in self.project.equipment:
            if eq_item.catalog_item:
                hours = eq_item.catalog_item.labor_hours or 0
                qty = eq_item.quantity or 1

                resources = self.db.query(Resource).all()
                if resources:
                    avg_rate = sum(
                        r.hourly_rate for r in resources if r.hourly_rate
                    ) / len(resources)

                total_labor += hours * qty * avg_rate

        if total_labor == 0:
            QMessageBox.information(
                self, "Расчёт труда",
                "Нет данных для расчёта.\n"
                "Добавьте оборудование с нормочасами или сотрудников со ставками."
            )
            return

        # ПРОВЕРКА: есть ли уже статья "Труд"?
        existing_labor = self.db.query(BudgetItem).filter(
            BudgetItem.project_id == self.project.id,
            BudgetItem.category == "Труд"
        ).first()

        if existing_labor:
            # Обновляем существующую запись
            existing_labor.amount = total_labor
            existing_labor.note = f"Авторасчёт (обновлено): нормочасы × средняя ставка ({avg_rate:.0f} ₽/ч)"
        else:
            # Создаем новую запись
            new_item = BudgetItem(
                project_id=self.project.id,
                category="Труд",
                amount=total_labor,
                note=f"Авторасчёт: нормочасы × средняя ставка ({avg_rate:.0f} ₽/ч)"
            )
            self.db.add(new_item)

        self.db.commit()
        self._load_budget_items()
        self._recalculate()

        QMessageBox.information(
            self, "Готово",
            f"Стоимость труда обновлена: {self._format_money(total_labor)}"
        )

    def _recalculate(self):
        """Пересчитывает все показатели."""
        # 1. Основное оборудование (из спецификации)
        materials = self.project.equipment_total or 0
        self.lbl_materials.setText(self._format_money(materials))
        self.lbl_equipment_total.setText(self._format_money(materials))

        # 2. Прочие затраты (из BudgetItem)
        budget_items = self.db.query(BudgetItem).filter(
            BudgetItem.project_id == self.project.id
        ).all()
        labor = sum(b.amount for b in budget_items if b.category == "Труд")
        subcontract = sum(b.amount for b in budget_items if b.category == "Субподряд")
        purchased = sum(
            b.amount for b in budget_items if b.category == "Покупные изделия"
        )
        other_total = sum(b.amount for b in budget_items)

        self.lbl_labor.setText(self._format_money(labor))
        self.lbl_subcontract.setText(self._format_money(subcontract))
        self.lbl_purchased.setText(self._format_money(purchased))
        self.lbl_other_total.setText(self._format_money(other_total))

        # 3. Расчёт по формулам из «Калькуляции Сочи»
        esn = labor * self.ESN_RATE
        overhead = labor * self.OVERHEAD_RATE
        self.lbl_esn.setText(self._format_money(esn))
        self.lbl_overhead.setText(self._format_money(overhead))

        # Себестоимость = Материалы + Зарплата + ЕСН + Накладные + Субподряд + Покупные
        cost_price = materials + labor + esn + overhead + subcontract + purchased
        self.lbl_cost_price.setText(self._format_money(cost_price))

        # Прибыль (2100% от зарплаты — как в калькуляции)
        profit = labor * self.PROFIT_RATE
        self.lbl_profit.setText(self._format_money(profit))

        # Стоимость без НДС
        no_vat = cost_price + profit
        self.lbl_no_vat.setText(self._format_money(no_vat))

        # НДС 22%
        vat = no_vat * self.VAT_RATE
        self.lbl_vat.setText(self._format_money(vat))

        # Стоимость с НДС
        with_vat = no_vat + vat
        self.lbl_with_vat.setText(self._format_money(with_vat))

        # 4. Маржа
        contract = self.project.contract_sum or 0

        margin = contract - with_vat
        self.lbl_margin.setText(self._format_money(margin))

        if with_vat > 0:
            margin_percent = (margin / with_vat) * 100
        else:
            margin_percent = 0
        self.lbl_margin_percent.setText(f"{margin_percent:.1f} %")

        # Подсветка отрицательной маржи
        if margin < 0:
            self.lbl_margin.setStyleSheet(
                "font-size: 18px; font-weight: bold; color: #e74c3c;"
            )
            self.lbl_margin_percent.setStyleSheet(
                "font-size: 16px; font-weight: bold; color: #e74c3c;"
            )
        else:
            self.lbl_margin.setStyleSheet(
                "font-size: 18px; font-weight: bold; color: #27ae60;"
            )
            self.lbl_margin_percent.setStyleSheet(
                "font-size: 16px; font-weight: bold; color: #27ae60;"
            )

    def _save_contract(self):
        """Сохраняет договорную сумму в проект."""
        try:
            contract = (
                float(self.edt_contract.text()) if self.edt_contract.text() else 0
            )
            self.project.contract_sum = contract
            self.db.commit()
            QMessageBox.information(
                self, "Сохранено",
                f"Договорная сумма обновлена: {self._format_money(contract)}"
            )
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Введите корректную сумму")