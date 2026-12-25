# views/project_passport_tab.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QDateEdit, QComboBox, QTextEdit,
    QGroupBox, QLabel, QPushButton, QTableView,
    QHeaderView, QMessageBox, QSplitter
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QDate
from sqlalchemy.orm import Session

from models import Project, ProjectStage, ProjectPayment


class StagesTableModel(QAbstractTableModel):
    """Таблица этапов проекта."""
    HEADERS = [
        "№", "Этап", "Ответственный", "% влияния", "План начало",
        "План конец", "Прогноз конец", "Факт начало", "Готовность %",
        "Статус", "Отклонение (дн)", "Следующее действие"
    ]

    def __init__(self, project: Project):
        super().__init__()
        self.project = project

    @property
    def stages(self):
        return self.project.stages

    def rowCount(self, parent=QModelIndex()):
        return len(self.stages)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        stage = self.stages[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return str(stage.priority or index.row() + 1)
            if col == 1:
                return stage.name
            if col == 2:
                return stage.responsible or "—"
            if col == 3:
                return f"{stage.influence_percent:.0f}%"
            if col == 4:
                return stage.planned_start.strftime(
                    "%d.%m.%Y"
                ) if stage.planned_start else "—"
            if col == 5:
                return stage.planned_end.strftime(
                    "%d.%m.%Y"
                ) if stage.planned_end else "—"
            if col == 6:
                return stage.forecast_end.strftime(
                    "%d.%m.%Y"
                ) if stage.forecast_end else "—"
            if col == 7:
                return stage.fact_start.strftime(
                    "%d.%m.%Y"
                ) if stage.fact_start else "—"
            if col == 8:
                return f"{stage.readiness}%"
            if col == 9:
                return stage.status or "—"
            if col == 10:
                return str(stage.deviation_days) if stage.deviation_days else "—"
            if col == 11:
                return stage.next_action or "—"

        # Подсветка просроченных этапов
        if role == Qt.ItemDataRole.BackgroundRole:
            from PyQt6.QtGui import QBrush, QColor
            color = stage.health_color
            color_value = color.value if hasattr(color, "value") else color
            if color_value == "🔴":
                return QBrush(QColor(255, 200, 200))
            elif color_value == "🟡":
                return QBrush(QColor(255, 245, 200))
        return None


class PaymentsTableModel(QAbstractTableModel):
    """Таблица платежей проекта."""
    HEADERS = [
        "ID", "Платёж", "Условие", "Сумма (₽)", "Плановая дата",
        "Факт", "Получено (₽)", "Остаток (₽)", "Просрочка (дн)", "Статус"
    ]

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

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return pay.payment_id
            if col == 1:
                return pay.name
            if col == 2:
                return pay.condition or "—"
            if col == 3:
                return f"{pay.amount:,.0f}".replace(",", " ")
            if col == 4:
                return pay.planned_date.strftime(
                    "%d.%m.%Y"
                ) if pay.planned_date else "—"
            if col == 5:
                return pay.fact_date.strftime("%d.%m.%Y") if pay.fact_date else "—"
            if col == 6:
                return f"{pay.received:,.0f}".replace(",", " ")
            if col == 7:
                return f"{pay.remaining:,.0f}".replace(",", " ")
            if col == 8:
                return str(pay.overdue_days)
            if col == 9:
                return pay.status or "—"
        return None


class ProjectPassportTab(QWidget):
    """Вкладка «Паспорт проекта»."""

    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # ===== Группа «Реквизиты» =====
        req_group = QGroupBox("Реквизиты проекта")
        req_layout = QFormLayout()

        self.lbl_code = QLabel(self.project.code or "—")
        self.lbl_name = QLabel(f"<b>{self.project.name}</b>")
        self.lbl_customer = QLabel(self.project.customer or "—")
        self.lbl_end_customer = QLabel(self.project.end_customer or "—")
        self.lbl_gip = QLabel(self.project.gip or "—")
        contract_text = (
            f"{self.project.contract_sum:,.2f} ₽".replace(",", " ")
            if self.project.contract_sum is not None
            else "Не указана"
        )

        self.lbl_contract = QLabel(
            f"<b>{contract_text}</b>"
        )

        req_layout.addRow("Шифр:", self.lbl_code)
        req_layout.addRow("Название:", self.lbl_name)
        req_layout.addRow("Контрагент:", self.lbl_customer)
        req_layout.addRow("Конечный заказчик:", self.lbl_end_customer)
        req_layout.addRow("ГИП:", self.lbl_gip)
        req_layout.addRow("Договорная сумма:", self.lbl_contract)
        req_group.setLayout(req_layout)
        layout.addWidget(req_group)

        # ===== Группа «KPI Пульта» (как в твоём Excel) =====
        kpi_group = QGroupBox("Пульт управления")
        kpi_layout = QHBoxLayout()

        color = self.project.health_color
        color_value = color.value if hasattr(color, "value") else color
        self.kpi_health = self._create_kpi_card(
            "Общий статус",
            color_value
        )
        self.kpi_readiness = self._create_kpi_card(
            "Готовность",
            self._calc_total_readiness()
        )
        self.kpi_forecast = self._create_kpi_card(
            "Прогноз окончания",
            self.project.end_date.strftime("%d.%m.%Y") if self.project.end_date else "—"
        )
        self.kpi_remaining = self._create_kpi_card(
            "Остаток к получению",
            f"{self.project.total_remaining:,.0f} ₽".replace(",", " ")
        )

        kpi_layout.addWidget(self.kpi_health)
        kpi_layout.addWidget(self.kpi_readiness)
        kpi_layout.addWidget(self.kpi_forecast)
        kpi_layout.addWidget(self.kpi_remaining)
        kpi_group.setLayout(kpi_layout)
        layout.addWidget(kpi_group)

        # ===== Таблица этапов =====
        stages_group = QGroupBox("Ключевые этапы")
        stages_layout = QVBoxLayout()

        self.stages_model = StagesTableModel(self.project)
        self.stages_table = QTableView()
        self.stages_table.setModel(self.stages_model)
        self.stages_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.stages_table.setMaximumHeight(200)
        stages_layout.addWidget(self.stages_table)

        stages_group.setLayout(stages_layout)
        layout.addWidget(stages_group)

        # ===== Таблица платежей =====
        payments_group = QGroupBox("Платежи и договорные события")
        payments_layout = QVBoxLayout()

        self.payments_model = PaymentsTableModel(self.project)
        self.payments_table = QTableView()
        self.payments_table.setModel(self.payments_model)
        self.payments_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        payments_layout.addWidget(self.payments_table)

        payments_group.setLayout(payments_layout)
        layout.addWidget(payments_group)

    def _create_kpi_card(self, title, value):
        """Создаёт KPI-карточку."""
        card = QGroupBox()
        card.setStyleSheet(
            """
            QGroupBox {
                border: 2px solid #3498db;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """
        )
        layout = QVBoxLayout(card)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_value = QLabel(str(value))
        lbl_value.setStyleSheet("font-size: 18px; font-weight: bold; color: #2c3e50;")
        lbl_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_value)
        return card

    def _calc_total_readiness(self):
        """Средневзвешенная готовность по этапам."""
        if not self.project.stages:
            return "0%"
        total_weight = sum(s.influence_percent for s in self.project.stages)
        if total_weight == 0:
            total_weight = len(self.project.stages)
            weighted_sum = sum(s.readiness for s in self.project.stages)
        else:
            weighted_sum = sum(
                s.readiness * s.influence_percent for s in self.project.stages
            )
        readiness = weighted_sum / total_weight
        return f"{readiness:.0f}%"