# views/consolidated_finance_view.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView,
    QPushButton, QLineEdit, QLabel, QHeaderView,
    QComboBox, QGroupBox, QMessageBox, QFileDialog,
    QAbstractItemView
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PyQt6.QtGui import QColor, QBrush
from sqlalchemy.orm import Session
import pandas as pd
from datetime import date

from models import Project, ProjectStatus, BudgetItem
from database import SessionLocal


class ConsolidatedTableModel(QAbstractTableModel):
    """Модель сводной таблицы по всем проектам."""

    HEADERS = [
        "Проект", "Шифр", "Заказчик", "ГИП", "Статус",
        "Договор (₽)", "Бюджет (₽)", "Получено (₽)",
        "Разница Договор/Бюджет (₽)", "Разница (%)", "Маржа (%)"
    ]

    def __init__(self, db: Session):
        super().__init__()
        self.db = db
        self.data_list = []
        self.all_rows = []

        self.search_text = ""
        self.status_filter = None
        self.gip_filter = None
        self.customer_filter = None
        self.project_filter = None
        self.reload()

    def reload(self):
        self.beginResetModel()
        projects = self.db.query(Project).filter(
            Project.status != ProjectStatus.ARCHIVED
        ).all()

        self.all_rows = []
        for p in projects:
            # Бюджет = оборудование + прочие затраты
            equipment_total = p.equipment_total or 0
            budget_items_total = sum(b.amount or 0 for b in p.budget_items)
            budget = equipment_total + budget_items_total

            # Факт = полученные платежи
            fact = p.total_received or 0

            contract = p.contract_sum or 0
            deviation = contract - budget
            deviation_percent = (deviation / budget * 100) if budget > 0 else 0
            margin_percent = (deviation / contract * 100) if contract > 0 else 0

            self.data_list.append({
                'project': p,
                'project_id': p.id,
                'name': p.name,
                'code': p.code or "—",
                'customer': p.customer or "—",
                'gip': p.gip or "—",
                'status': p.status.value if p.status else "—",
                'contract': contract,
                'budget': budget,
                'fact': fact,
                'deviation': deviation,
                'deviation_percent': deviation_percent,
                'margin_percent': margin_percent,
            })

        self._filter_data()
        self.endResetModel()

    def set_filters(
        self,
        search_text="",
        status=None,
        gip=None,
        customer=None,
        project_id=None
    ):
        """Устанавливает фильтры сводных финансов."""

        self.beginResetModel()

        self.search_text = search_text.strip().lower()
        self.status_filter = status
        self.gip_filter = gip
        self.customer_filter = customer
        self.project_filter = project_id

        self._filter_data()

        self.endResetModel()

    def _filter_data(self):
        """Фильтрует предварительно рассчитанные строки."""

        result = []

        for row in self.all_rows:

            searchable_text = " ".join([
                row["name"] or "",
                row["code"] or "",
                row["customer"] or "",
                row["gip"] or ""
            ]).lower()

            if (
                    self.search_text
                    and self.search_text not in searchable_text
            ):
                continue

            if (
                    self.status_filter is not None
                    and row["project"].status != self.status_filter
            ):
                continue

            if (
                    self.gip_filter
                    and row["gip"] != self.gip_filter
            ):
                continue

            if (
                    self.customer_filter
                    and row["customer"] != self.customer_filter
            ):
                continue

            if (
                    self.project_filter is not None
                    and row["project_id"] != self.project_filter
            ):
                continue

            result.append(row)

        self.data_list = result

    def rowCount(self, parent=QModelIndex()):
        return len(self.data_list)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row = self.data_list[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return row['name']
            if col == 1:
                return row['code']
            if col == 2:
                return row['customer']
            if col == 3:
                return row['gip']
            if col == 4:
                return row['status']
            if col == 5:
                return self._fmt(row['contract'])
            if col == 6:
                return self._fmt(row['budget'])
            if col == 7:
                return self._fmt(row['fact'])
            if col == 8:
                return self._fmt(row['deviation'])
            if col == 9:
                return f"{row['deviation_percent']:.1f}%"
            if col == 10:
                return f"{row['margin_percent']:.1f}%"

        # Подсветка отрицательной маржи
        if role == Qt.ItemDataRole.BackgroundRole:
            if col in [8, 9, 10] and row['deviation'] < 0:
                return QBrush(QColor(255, 200, 200))  # Красный
            if col == 10 and row['margin_percent'] > 20:
                return QBrush(QColor(200, 255, 200))  # Зелёный

        return None

    def _fmt(self, value):
        """Форматирование денег."""
        return f"{value:,.0f}".replace(",", " ")


class ConsolidatedFinanceView(QWidget):
    """Окно консолидированных финансов портфеля."""

    def __init__(self):
        super().__init__()
        self.db: Session = SessionLocal()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)

        # Заголовок
        header = QHBoxLayout()
        title = QLabel("<h1>💰 Консолидированные финансы портфеля</h1>")
        header.addWidget(title)
        header.addStretch()

        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_refresh.setStyleSheet("padding: 10px 20px;")
        self.btn_refresh.clicked.connect(self._reload)
        header.addWidget(self.btn_refresh)

        self.btn_export = QPushButton("📥 Экспорт в Excel")
        self.btn_export.setStyleSheet(
            "padding: 10px 20px; background-color: #27ae60; color: white;"
        )
        self.btn_export.clicked.connect(self._export_excel)
        header.addWidget(self.btn_export)

        layout.addLayout(header)

        # Панель фильтров
        filter_group = QGroupBox("Фильтры")
        filter_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Поиск по названию / заказчику...")
        self.search_input.textChanged.connect(self._apply_filter)
        self.search_input.setStyleSheet("padding: 8px;")
        self.search_input.setMinimumWidth(300)

        self.cmb_status = QComboBox()
        self.cmb_status.addItem("Все статусы", None)
        for s in ProjectStatus:
            self.cmb_status.addItem(s.value, s)
        self.cmb_status.currentIndexChanged.connect(self._apply_filter)

        self.cmb_gip = QComboBox()
        self.cmb_gip.addItem("Все ГИПы", None)
        gips = set(p.gip for p in self.db.query(Project).all() if p.gip)
        for gip in sorted(gips):
            self.cmb_gip.addItem(gip, gip)
        self.cmb_gip.currentIndexChanged.connect(self._apply_filter)

        self.cmb_customer = QComboBox()
        self.cmb_customer.addItem("Все заказчики", None)

        customers = {
            p.customer
            for p in self.db.query(Project).all()
            if p.customer
        }

        for customer in sorted(customers):
            self.cmb_customer.addItem(customer, customer)

        self.cmb_customer.currentIndexChanged.connect(
            self._apply_filter
        )

        self.cmb_project = QComboBox()
        self.cmb_project.addItem("Все проекты", None)

        projects = (
            self.db.query(Project)
            .order_by(Project.name)
            .all()
        )

        for project in projects:
            title = f"{project.code or '—'} | {project.name}"

            self.cmb_project.addItem(
                title,
                project.id
            )

        self.cmb_project.currentIndexChanged.connect(
            self._apply_filter
        )

        self.btn_clear_filters = QPushButton("Сбросить")
        self.btn_clear_filters.clicked.connect(
            self._clear_filters
        )

        filter_layout.addWidget(self.search_input)
        filter_layout.addWidget(self.cmb_status)
        filter_layout.addWidget(self.cmb_gip)
        filter_layout.addWidget(self.cmb_customer)
        filter_layout.addWidget(self.cmb_project)
        filter_layout.addWidget(self.btn_clear_filters)
        filter_layout.addStretch()
        filter_group.setLayout(filter_layout)
        layout.addWidget(filter_group)

        # KPI-карточки
        kpi_layout = QHBoxLayout()
        self.kpi_total_contract = self._create_kpi_card(
            "Общий договор",
            "0 ₽",
            "#3498db"
        )
        self.kpi_total_budget = self._create_kpi_card("Общий бюджет", "0 ₽", "#e67e22")
        self.kpi_total_margin = self._create_kpi_card("Общая маржа", "0 ₽", "#27ae60")
        self.kpi_avg_margin = self._create_kpi_card(
            "Средняя рентабельность",
            "0%",
            "#9b59b6"
        )

        kpi_layout.addWidget(self.kpi_total_contract)
        kpi_layout.addWidget(self.kpi_total_budget)
        kpi_layout.addWidget(self.kpi_total_margin)
        kpi_layout.addWidget(self.kpi_avg_margin)
        layout.addLayout(kpi_layout)

        # Таблица
        self.model = ConsolidatedTableModel(self.db)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setStyleSheet("font-size: 12px;")
        layout.addWidget(self.table)

        # Итоговая строка
        self.lbl_totals = QLabel()
        self.lbl_totals.setStyleSheet(
            """
            font-size: 14px; font-weight: bold; padding: 15px;
            background-color: #ecf0f1; border-radius: 5px;
        """
        )
        layout.addWidget(self.lbl_totals)

        self._update_totals()

    def _create_kpi_card(self, title, value, color):
        """Создаёт KPI-карточку."""
        card = QGroupBox()
        card.setStyleSheet(
            f"""
            QGroupBox {{
                border: 3px solid {color};
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
            }}
        """
        )
        card_layout = QVBoxLayout(card)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_value = QLabel(str(value))
        lbl_value.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {color};")
        lbl_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(lbl_title)
        card_layout.addWidget(lbl_value)
        return card

    def _reload(self):
        self.model.reload()
        self._apply_filter()
        self._update_totals()

    def _apply_filter(self, *_):
        """Применяет фильтры к сводным финансам."""

        self.model.set_filters(
            search_text=self.search_input.text(),
            status=self.cmb_status.currentData(),
            gip=self.cmb_gip.currentData(),
            customer=self.cmb_customer.currentData(),
            project_id=self.cmb_project.currentData()
        )

        self._update_totals()

    def _update_totals(self):
        """Обновляет итоговые показатели."""
        total_contract = sum(row['contract'] for row in self.model.data_list)
        total_budget = sum(row['budget'] for row in self.model.data_list)
        total_margin = sum(row['deviation'] for row in self.model.data_list)

        if total_contract > 0:
            avg_margin = (total_margin / total_contract) * 100
        else:
            avg_margin = 0

        # Обновляем KPI-карточки
        for card, val in [
            (self.kpi_total_contract, self._fmt_money(total_contract)),
            (self.kpi_total_budget, self._fmt_money(total_budget)),
            (self.kpi_total_margin, self._fmt_money(total_margin)),
            (self.kpi_avg_margin, f"{avg_margin:.1f}%")
        ]:
            labels = card.findChildren(QLabel)
            if len(labels) >= 2:
                labels[1].setText(val)

        # Итоговая строка
        self.lbl_totals.setText(
            f"ИТОГО: Договор — {self._fmt_money(total_contract)} | "
            f"Бюджет — {self._fmt_money(total_budget)} | "
            f"Маржа — {self._fmt_money(total_margin)} | "
            f"Рентабельность — {avg_margin:.1f}%"
        )

    def _fmt_money(self, value):
        """Форматирование денег."""
        if abs(value) >= 1_000_000:
            return f"{value / 1_000_000:.1f} млн ₽"
        return f"{value:,.0f} ₽".replace(",", " ")

    def _export_excel(self):
        """Экспорт консолидированных финансов в Excel."""
        from utils.excel_exporter import export_consolidated_finance

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт",
            f"Консолидированные_финансы_{date.today().strftime('%Y%m%d')}.xlsx",
            "Excel (*.xlsx)"
        )
        if not file_path:
            return

        try:
            export_consolidated_finance(file_path, self.model.data_list)
            QMessageBox.information(self, "Экспорт", f"Отчёт сохранён:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка экспорта", str(e))

    def _clear_filters(self):
        """Сбрасывает фильтры сводных финансов."""

        controls = [
            self.search_input,
            self.cmb_status,
            self.cmb_gip,
            self.cmb_customer,
            self.cmb_project
        ]

        for control in controls:
            control.blockSignals(True)

        self.search_input.clear()
        self.cmb_status.setCurrentIndex(0)
        self.cmb_gip.setCurrentIndex(0)
        self.cmb_customer.setCurrentIndex(0)
        self.cmb_project.setCurrentIndex(0)

        for control in controls:
            control.blockSignals(False)

        self._apply_filter()