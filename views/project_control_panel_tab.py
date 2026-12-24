# views/project_control_panel_tab.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                              QGroupBox, QLabel, QTableWidget, QTableWidgetItem,
                              QHeaderView, QPushButton)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush
from sqlalchemy.orm import Session
from datetime import date

from models import Project, ProjectHealth
from utils.health_calculator import (calculate_stage_health,
                                      calculate_payment_health,
                                      calculate_project_health)


class ProjectControlPanelTab(QWidget):
    """ПУЛЬТ УПРАВЛЕНИЯ — главный экран ГИПа для еженедельного статуса."""

    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self._init_ui()
        self._refresh()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # Заголовок
        header = QHBoxLayout()
        title = QLabel("<h1>📊 Пульт управления проектом</h1>")
        header.addWidget(title)
        header.addStretch()

        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_refresh.setStyleSheet("padding: 10px 20px; font-size: 13px;")
        self.btn_refresh.clicked.connect(self._refresh)
        header.addWidget(self.btn_refresh)
        layout.addLayout(header)

        # Информация о проекте
        info_group = QGroupBox("Проект")
        info_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #34495e;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """)
        info_layout = QHBoxLayout()
        self.lbl_project = QLabel()
        self.lbl_project.setStyleSheet("font-size: 13px;")
        self.lbl_project.setWordWrap(True)
        info_layout.addWidget(self.lbl_project)
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        # KPI-карточки (2 ряда по 3)
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(15)

        self.kpi_status = self._create_kpi_card("Общий статус", "—", "#3498db")
        self.kpi_readiness = self._create_kpi_card("Готовность", "—", "#27ae60")
        self.kpi_forecast = self._create_kpi_card("Прогноз окончания", "—", "#9b59b6")
        self.kpi_risk_boundary = self._create_kpi_card("Граница риска", "—", "#e67e22")
        self.kpi_remaining = self._create_kpi_card("Остаток к получению", "—", "#16a085")
        self.kpi_red_positions = self._create_kpi_card("Красные / Жёлтые", "—", "#e74c3c")

        kpi_grid.addWidget(self.kpi_status, 0, 0)
        kpi_grid.addWidget(self.kpi_readiness, 0, 1)
        kpi_grid.addWidget(self.kpi_forecast, 0, 2)
        kpi_grid.addWidget(self.kpi_risk_boundary, 1, 0)
        kpi_grid.addWidget(self.kpi_remaining, 1, 1)
        kpi_grid.addWidget(self.kpi_red_positions, 1, 2)
        layout.addLayout(kpi_grid)

        # Таблица красных и жёлтых позиций
        red_group = QGroupBox("🔴 Красные и 🟡 Жёлтые позиции (требуют решения / обсуждения)")
        red_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #e74c3c;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """)
        red_layout = QVBoxLayout()

        self.red_table = QTableWidget()
        self.red_table.setColumnCount(7)
        self.red_table.setHorizontalHeaderLabels([
            "Тип", "№", "Наименование", "Ответственный",
            "Плановая дата", "Отклонение", "Следующее действие"
        ])
        self.red_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.red_table.setMinimumHeight(250)
        self.red_table.setStyleSheet("""
            QTableWidget { font-size: 12px; gridline-color: #bdc3c7; }
            QHeaderView::section {
                background-color: #34495e; color: white;
                padding: 8px; font-weight: bold;
            }
        """)
        red_layout.addWidget(self.red_table)

        rule_label = QLabel(
            "<i>Правило работы: 🔴 Красные позиции требуют решения или эскалации. "
            "🟡 Жёлтые позиции обсуждаются на еженедельном статусе. "
            "Детали изменяются на профильных вкладках (Этапы, Платежи, Риски).</i>"
        )
        rule_label.setStyleSheet("color: #7f8c8d; font-size: 11px; padding: 5px;")
        rule_label.setWordWrap(True)
        red_layout.addWidget(rule_label)

        red_group.setLayout(red_layout)
        layout.addWidget(red_group)

        layout.addStretch()

    def _create_kpi_card(self, title, value, color):
        card = QGroupBox()
        card.setStyleSheet(f"""
            QGroupBox {{
                border: 3px solid {color};
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
                background-color: white;
                min-height: 100px;
            }}
        """)
        card_layout = QVBoxLayout(card)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_value = QLabel(str(value))
        lbl_value.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {color};")
        lbl_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(lbl_title)
        card_layout.addWidget(lbl_value)
        card._value_label = lbl_value
        return card

    def _set_kpi(self, card, value, color=None):
        card._value_label.setText(str(value))
        if color:
            card._value_label.setStyleSheet(
                f"font-size: 22px; font-weight: bold; color: {color};"
            )

    def _refresh(self):
        self.db.refresh(self.project)

        # Информация о проекте
        self.lbl_project.setText(
            f"<b>{self.project.name}</b> | Шифр: {self.project.code or '—'}<br>"
            f"ГИП: {self.project.gip or '—'} | Контрагент: {self.project.customer or '—'}<br>"
            f"Периодичность: Еженедельно, по средам | Дата статуса: {date.today().strftime('%d.%m.%Y')}"
        )

        # 1. Общий статус
        health = calculate_project_health(self.project)
        color_map = {
            ProjectHealth.GREEN: ("#27ae60", "🟢 В норме"),
            ProjectHealth.YELLOW: ("#f39c12", "🟡 Требует внимания"),
            ProjectHealth.RED: ("#e74c3c", "🔴 Критическая ситуация"),
        }
        color, text = color_map.get(health, ("#95a5a6", "—"))
        self._set_kpi(self.kpi_status, text, color)

        # 2. Готовность (средневзвешенная)
        readiness = self._calc_weighted_readiness()
        self._set_kpi(self.kpi_readiness, f"{readiness:.0f}%")

        # 3. Прогноз окончания
        forecast_date = self._calc_forecast_date()
        self._set_kpi(
            self.kpi_forecast,
            forecast_date.strftime("%d.%m.%Y") if forecast_date else "—"
        )

        # 4. Граница риска
        risk_boundary = self._calc_risk_boundary()
        if risk_boundary:
            days_until = (risk_boundary['date'] - date.today()).days
            if days_until < 0:
                text = f"🔴 ПРОСРОЧЕНО ({risk_boundary['name']})"
                color = "#e74c3c"
            elif days_until <= 7:
                text = f"⚠ {days_until} дн. ({risk_boundary['name']})"
                color = "#f39c12"
            else:
                text = f"{days_until} дн. ({risk_boundary['name']})"
                color = "#27ae60"
        else:
            text = "—"
            color = "#95a5a6"
        self._set_kpi(self.kpi_risk_boundary, text, color)

        # 5. Остаток к получению
        remaining = self.project.total_remaining or 0
        self._set_kpi(self.kpi_remaining, f"{remaining:,.0f} ₽".replace(",", " "))

        # 6. Красные/жёлтые позиции
        red_items = self._get_red_positions()
        yellow_items = self._get_yellow_positions()
        self._set_kpi(
            self.kpi_red_positions,
            f"🔴 {len(red_items)}  🟡 {len(yellow_items)}",
            "#e74c3c" if red_items else "#f39c12" if yellow_items else "#27ae60"
        )

        # Таблица красных/жёлтых позиций
        self._fill_red_yellow_table(red_items, yellow_items)

    def _calc_weighted_readiness(self):
        if not self.project.stages:
            return 0
        total_weight = sum(s.influence_percent or 0 for s in self.project.stages)
        if total_weight == 0:
            total_weight = len(self.project.stages)
            return sum(s.readiness or 0 for s in self.project.stages) / total_weight
        weighted_sum = sum(
            (s.readiness or 0) * (s.influence_percent or 0)
            for s in self.project.stages
        )
        return weighted_sum / total_weight

    def _calc_forecast_date(self):
        if not self.project.stages:
            return self.project.end_date
        forecast_dates = [
            s.forecast_end or s.planned_end
            for s in self.project.stages
            if s.forecast_end or s.planned_end
        ]
        return max(forecast_dates) if forecast_dates else self.project.end_date

    def _calc_risk_boundary(self):
        today = date.today()
        candidates = []
        for stage in self.project.stages:
            health = calculate_stage_health(stage)
            if health in (ProjectHealth.RED, ProjectHealth.YELLOW):
                target_date = stage.forecast_end or stage.planned_end
                if target_date:
                    candidates.append({'date': target_date, 'name': stage.name})
        for payment in self.project.payments:
            health = calculate_payment_health(payment)
            if health in (ProjectHealth.RED, ProjectHealth.YELLOW):
                if payment.planned_date:
                    candidates.append({'date': payment.planned_date, 'name': payment.name})
        return min(candidates, key=lambda x: x['date']) if candidates else None

    def _get_red_positions(self):
        red = []
        for stage in self.project.stages:
            if calculate_stage_health(stage) == ProjectHealth.RED:
                red.append({
                    'type': '🔴 Этап',
                    'priority': stage.priority or 0,
                    'name': stage.name,
                    'responsible': stage.responsible or "—",
                    'planned_date': stage.planned_end,
                    'deviation': stage.deviation_days,
                    'action': stage.next_action or "—",
                })
        for payment in self.project.payments:
            if calculate_payment_health(payment) == ProjectHealth.RED:
                overdue = (date.today() - payment.planned_date).days if payment.planned_date else 0
                red.append({
                    'type': '🔴 Платёж',
                    'priority': 0,
                    'name': f"{payment.payment_id}: {payment.name}",
                    'responsible': payment.responsible or "—",
                    'planned_date': payment.planned_date,
                    'deviation': overdue,
                    'action': payment.next_action or "—",
                })
        red.sort(key=lambda x: x['deviation'] or 0, reverse=True)
        return red

    def _get_yellow_positions(self):
        yellow = []
        for stage in self.project.stages:
            if calculate_stage_health(stage) == ProjectHealth.YELLOW:
                yellow.append({
                    'type': '🟡 Этап',
                    'priority': stage.priority or 0,
                    'name': stage.name,
                    'responsible': stage.responsible or "—",
                    'planned_date': stage.planned_end,
                    'deviation': stage.deviation_days,
                    'action': stage.next_action or "—",
                })
        for payment in self.project.payments:
            if calculate_payment_health(payment) == ProjectHealth.YELLOW:
                days_until = (payment.planned_date - date.today()).days if payment.planned_date else 0
                yellow.append({
                    'type': '🟡 Платёж',
                    'priority': 0,
                    'name': f"{payment.payment_id}: {payment.name}",
                    'responsible': payment.responsible or "—",
                    'planned_date': payment.planned_date,
                    'deviation': -days_until,
                    'action': payment.next_action or "—",
                })
        return yellow

    def _fill_red_yellow_table(self, red_items, yellow_items):
        all_items = red_items + yellow_items
        self.red_table.setRowCount(len(all_items))

        for row, item in enumerate(all_items):
            cells = [
                item['type'],
                str(item['priority']),
                item['name'],
                item['responsible'],
                item['planned_date'].strftime("%d.%m.%Y") if item['planned_date'] else "—",
                f"+{item['deviation']} дн." if item['deviation'] and item['deviation'] > 0 else
                f"{item['deviation']} дн." if item['deviation'] else "—",
                item['action'],
            ]
            for col, text in enumerate(cells):
                cell_item = QTableWidgetItem(str(text))
                cell_item.setFlags(cell_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col == 5 and item['deviation']:
                    if item['deviation'] > 0:
                        cell_item.setBackground(QBrush(QColor(255, 200, 200)))
                    elif item['deviation'] < 0:
                        cell_item.setBackground(QBrush(QColor(255, 245, 200)))
                self.red_table.setItem(row, col, cell_item)

            # Подсветка строки
            if "🔴" in item['type']:
                for col in range(7):
                    cell_item = self.red_table.item(row, col)
                    if cell_item and col != 5:
                        cell_item.setBackground(QBrush(QColor(255, 230, 230)))
            elif "🟡" in item['type']:
                for col in range(7):
                    cell_item = self.red_table.item(row, col)
                    if cell_item and col != 5:
                        cell_item.setBackground(QBrush(QColor(255, 250, 230)))