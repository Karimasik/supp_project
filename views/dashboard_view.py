# views/dashboard_view.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QGroupBox, QLabel, QScrollArea, QSplitter,
    QPushButton, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt
from sqlalchemy.orm import Session
import pyqtgraph as pg
from datetime import date, timedelta
import numpy as np

from models import Project, ProjectHealth, ProjectStatus, Task, ProjectPayment
from database import SessionLocal


class DashboardView(QWidget):
    """Дашборд портфеля проектов."""

    def __init__(self):
        super().__init__()
        self.db: Session = SessionLocal()
        self._init_ui()
        self._refresh()

    def _init_ui(self):
        # Скроллируемая область (на случай маленьких экранов)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")

        container = QWidget()
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)

        # ===== ЗАГОЛОВОК =====
        header = QHBoxLayout()
        title = QLabel("<h1>📊 Дашборд портфеля проектов</h1>")
        header.addWidget(title)
        header.addStretch()

        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_refresh.setStyleSheet("padding: 10px 20px; font-size: 13px;")
        self.btn_refresh.clicked.connect(self._refresh)
        header.addWidget(self.btn_refresh)

        self.btn_export = QPushButton("📥 Экспорт в PNG")
        self.btn_export.setStyleSheet("padding: 10px 20px; font-size: 13px;")
        self.btn_export.clicked.connect(self._export_png)
        header.addWidget(self.btn_export)

        main_layout.addLayout(header)

        # ===== KPI-КАРТОЧКИ =====
        kpi_group = QGroupBox("Ключевые показатели")
        kpi_group.setStyleSheet(
            """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #3498db;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 20px;
            }
        """
        )
        kpi_layout = QHBoxLayout()

        self.kpi_total = self._create_kpi_card("Всего проектов", "0", "#3498db")
        self.kpi_budget = self._create_kpi_card("Общий бюджет", "0 ₽", "#27ae60")
        self.kpi_equipment = self._create_kpi_card(
            "Оборудование в портфеле",
            "0 ₽",
            "#9b59b6"
        )
        self.kpi_received = self._create_kpi_card("Освоено факт", "0 ₽", "#16a085")
        self.kpi_margin = self._create_kpi_card("Прогноз маржи", "0 ₽", "#e67e22")

        kpi_layout.addWidget(self.kpi_total)
        kpi_layout.addWidget(self.kpi_budget)
        kpi_layout.addWidget(self.kpi_equipment)
        kpi_layout.addWidget(self.kpi_received)
        kpi_layout.addWidget(self.kpi_margin)

        kpi_group.setLayout(kpi_layout)
        main_layout.addWidget(kpi_group)

        # ===== ГРАФИКИ (2x2) =====
        charts_layout = QGridLayout()
        charts_layout.setSpacing(15)

        # 1. Pie Chart светофора
        self.health_chart = pg.PlotWidget(title="Распределение проектов по здоровью")
        self.health_chart.setBackground('w')
        self.health_chart.setMinimumHeight(300)
        charts_layout.addWidget(self.health_chart, 0, 0)

        # 2. Сводная Ганта по проектам (только ключевые вехи)
        self.gantt_chart = pg.PlotWidget(title="Сводная дорожная карта (ключевые вехи)")
        self.gantt_chart.setBackground('w')
        self.gantt_chart.setMinimumHeight(300)
        self.date_axis = pg.DateAxisItem(orientation='bottom')
        self.gantt_chart.setAxisItems({'bottom': self.date_axis})
        charts_layout.addWidget(self.gantt_chart, 0, 1)

        # 3. График денежных потоков (план vs факт)
        self.cashflow_chart = pg.PlotWidget(title="Денежные потоки: План vs Факт")
        self.cashflow_chart.setBackground('w')
        self.cashflow_chart.setMinimumHeight(300)
        self.cashflow_chart.setLabel('bottom', 'Месяц')
        self.cashflow_chart.setLabel('left', 'Сумма (₽)')
        self.cashflow_chart.addLegend()
        charts_layout.addWidget(self.cashflow_chart, 1, 0)

        # 4. Статусная сводка (текстовая таблица)
        status_group = QGroupBox("Сводка по проектам")
        status_layout = QVBoxLayout()
        self.status_table_label = QLabel()
        self.status_table_label.setStyleSheet(
            """
            font-size: 12px;
            padding: 10px;
            background-color: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 5px;
        """
        )
        self.status_table_label.setWordWrap(True)
        status_layout.addWidget(self.status_table_label)
        status_group.setLayout(status_layout)
        charts_layout.addWidget(status_group, 1, 1)

        main_layout.addLayout(charts_layout)

        scroll.setWidget(container)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)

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
                background-color: white;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: {color};
            }}
        """
        )
        layout = QVBoxLayout(card)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_value = QLabel(str(value))
        lbl_value.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {color};")
        lbl_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_value)
        return card

    def _refresh(self):
        """Пересчитывает все показатели."""
        projects = self.db.query(Project).filter(
            Project.status != ProjectStatus.ARCHIVED
        ).all()

        if not projects:
            return

        # ===== KPI =====
        total = len(projects)
        total_budget = sum(p.contract_sum or 0 for p in projects)
        total_equipment = sum(p.equipment_total or 0 for p in projects)
        total_received = sum(p.total_received or 0 for p in projects)

        # Прогноз маржи = договорная сумма - себестоимость (упрощённо)
        total_margin = 0
        for p in projects:
            budget = p.equipment_total or 0
            for item in p.budget_items:
                budget += item.amount or 0
            margin = (p.contract_sum or 0) - budget
            total_margin += margin

        # Обновляем значения через поиск QLabel
        for card, val in [
            (self.kpi_total, str(total)),
            (self.kpi_budget, self._fmt_money(total_budget)),
            (self.kpi_equipment, self._fmt_money(total_equipment)),
            (self.kpi_received, self._fmt_money(total_received)),
            (self.kpi_margin, self._fmt_money(total_margin))
        ]:
            labels = card.findChildren(QLabel)
            if len(labels) >= 2:
                labels[1].setText(val)

        # ===== PIE CHART СВЕТОФОРА =====
        self._draw_health_pie(projects)

        # ===== СВОДНАЯ ГАНТА =====
        self._draw_portfolio_gantt(projects)

        # ===== ДЕНЕЖНЫЕ ПОТОКИ =====
        self._draw_cashflow(projects)

        # ===== СТАТУСНАЯ СВОДКА =====
        self._draw_status_table(projects)

    def _fmt_money(self, value):
        """Форматирование денег."""
        if abs(value) >= 1_000_000:
            return f"{value / 1_000_000:.1f} млн ₽"
        return f"{value:,.0f} ₽".replace(",", " ")

    def _draw_health_pie(self, projects):
        """Рисует Pie Chart распределения по здоровью."""
        self.health_chart.clear()

        counts = {
            ProjectHealth.GREEN: 0,
            ProjectHealth.YELLOW: 0,
            ProjectHealth.RED: 0,
        }
        for p in projects:
            health = p.health_color
            counts[health] = counts.get(health, 0) + 1

        total = sum(counts.values())
        if total == 0:
            return

        # Рисуем секторы через BarGraphItem (pyqtgraph не имеет встроенного PieChart)
        # Используем хак: рисуем круги разного размера
        colors = {
            ProjectHealth.GREEN: (46, 204, 113),
            ProjectHealth.YELLOW: (241, 196, 15),
            ProjectHealth.RED: (231, 76, 60),
        }
        labels = {
            ProjectHealth.GREEN: "🟢 Зелёный",
            ProjectHealth.YELLOW: "🟡 Жёлтый",
            ProjectHealth.RED: "🔴 Красный",
        }

        # Рисуем как горизонтальные бары (пропорционально)
        y_pos = 0
        for health, count in counts.items():
            if count == 0:
                continue
            percent = count / total * 100
            bar = pg.BarGraphItem(
                x0=[0], y=[y_pos], height=0.8, width=percent,
                brush=colors[health]
            )
            self.health_chart.addItem(bar)

            # Подпись
            text = pg.TextItem(
                f"{labels[health]}: {count} ({percent:.0f}%)",
                color='black', anchor=(0, 0.5)
            )
            text.setPos(percent + 2, y_pos + 0.4)
            self.health_chart.addItem(text)

            y_pos += 1

        self.health_chart.setYRange(-0.5, y_pos - 0.5)
        self.health_chart.setXRange(0, 110)
        self.health_chart.hideAxis('bottom')
        self.health_chart.hideAxis('left')

    def _draw_portfolio_gantt(self, projects):
        """Рисует сводную Ганту по всем проектам (только вехи)."""
        self.gantt_chart.clear()

        epoch = date(1970, 1, 1)
        y_positions = []
        bars = []
        colors = []
        labels = []

        for i, project in enumerate(projects[:10]):  # Ограничим 10 проектами
            # Находим ключевые вехи (задачи с is_milestone=True)
            milestones = [t for t in project.tasks if
                t.is_milestone and t.start_date and t.end_date]
            if not milestones:
                continue

            # Рисуем общий диапазон проекта
            start = min(t.start_date for t in milestones)
            end = max(t.end_date for t in milestones)

            x0 = (start - epoch).total_seconds()
            x1 = (end - epoch).total_seconds()
            width = x1 - x0

            y_positions.append(i)
            bars.append((x0, width))

            # Цвет по здоровью проекта
            health = project.health_color
            if health == ProjectHealth.GREEN:
                colors.append((46, 204, 113, 180))
            elif health == ProjectHealth.YELLOW:
                colors.append((241, 196, 15, 180))
            else:
                colors.append((231, 76, 60, 180))

            labels.append(f"{project.code or ''} {project.name}")

        if not bars:
            return

        x_vals = [b[0] for b in bars]
        widths = [b[1] for b in bars]

        bg = pg.BarGraphItem(
            x0=x_vals, y=y_positions, height=0.6, width=widths, brushes=colors
        )
        self.gantt_chart.addItem(bg)

        # Подписи проектов
        self.gantt_chart.setYRange(-0.5, len(labels) - 0.5)
        y_ticks = [(i, labels[i]) for i in range(len(labels))]
        self.gantt_chart.getAxis('left').setTicks([y_ticks])

        # Линия "сегодня"
        today_ts = (date.today() - epoch).total_seconds()
        today_line = pg.InfiniteLine(
            pos=today_ts, angle=90, movable=False,
            pen=pg.mkPen('r', width=2, style=Qt.PenStyle.DashLine)
        )
        self.gantt_chart.addItem(today_line)

    def _draw_cashflow(self, projects):
        """Рисует график денежных потоков (план vs факт) по месяцам."""
        self.cashflow_chart.clear()

        # Собираем платежи по месяцам
        today = date.today()
        months = []
        plan_values = []
        fact_values = []

        for i in range(-3, 10):  # От 3 месяцев назад до 10 вперёд
            month_date = today.replace(day=1) + timedelta(days=30 * i)
            months.append(month_date.strftime("%b %y"))

            plan_sum = 0
            fact_sum = 0

            for p in projects:
                for pay in p.payments:
                    if pay.planned_date and pay.planned_date.year == month_date.year and pay.planned_date.month == month_date.month:
                        plan_sum += pay.amount or 0
                    if pay.fact_date and pay.fact_date.year == month_date.year and pay.fact_date.month == month_date.month:
                        fact_sum += pay.received or 0

            plan_values.append(plan_sum)
            fact_values.append(fact_sum)

        # Рисуем линии
        x = list(range(len(months)))

        plan_line = pg.PlotDataItem(
            x, plan_values, pen=pg.mkPen('b', width=2),
            name='План', symbol='o'
        )
        fact_line = pg.PlotDataItem(
            x, fact_values, pen=pg.mkPen('g', width=2),
            name='Факт', symbol='s'
        )

        self.cashflow_chart.addItem(plan_line)
        self.cashflow_chart.addItem(fact_line)

        # Подписи месяцев
        ticks = [(i, months[i]) for i in range(len(months))]
        self.cashflow_chart.getAxis('bottom').setTicks([ticks])

    def _draw_status_table(self, projects):
        """Рисует текстовую сводку по проектам."""
        html = "<table style='width:100%; border-collapse: collapse;'>"
        html += "<tr style='background-color:#3498db; color:white;'>"
        html += "<th style='padding:8px;'>Проект</th>"
        html += "<th style='padding:8px;'>Статус</th>"
        html += "<th style='padding:8px;'>Бюджет</th>"
        html += "<th style='padding:8px;'>Готовность</th>"
        html += "</tr>"

        for p in projects[:15]:  # Показываем первые 15
            health = p.health_color.value
            readiness = "—"
            if p.stages:
                total_weight = sum(s.influence_percent for s in p.stages) or len(
                    p.stages
                )
                weighted_sum = sum(
                    (s.readiness or 0) * (s.influence_percent or 1) for s in p.stages
                )
                readiness = f"{weighted_sum / total_weight:.0f}%"

            html += f"<tr style='border-bottom:1px solid #ddd;'>"
            html += f"<td style='padding:8px;'>{health} {p.name}</td>"
            html += (
                f"<td style='padding:8px;'>{p.status.value if p.status else '—'}</td>"
            )
            html += (
                f"<td style='padding:8px;'>{self._fmt_money(p.contract_sum or 0)}</td>"
            )
            html += f"<td style='padding:8px;'>{readiness}</td>"
            html += "</tr>"

        html += "</table>"
        self.status_table_label.setText(html)

    def _export_png(self):
        """Экспорт дашборда в PNG."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить дашборд", "dashboard.png", "PNG (*.png)"
        )
        if not file_path:
            return

        try:
            # Экспортируем каждый график отдельно
            self.health_chart.plotItem.getViewBox().setBackgroundColor('w')
            exporter = pg.exporters.ImageExporter(self.health_chart.plotItem)
            exporter.export(file_path.replace('.png', '_health.png'))

            exporter = pg.exporters.ImageExporter(self.gantt_chart.plotItem)
            exporter.export(file_path.replace('.png', '_gantt.png'))

            exporter = pg.exporters.ImageExporter(self.cashflow_chart.plotItem)
            exporter.export(file_path.replace('.png', '_cashflow.png'))

            QMessageBox.information(
                self, "Экспорт",
                f"Графики экспортированы в:\n{file_path.replace('.png', '_*.png')}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Ошибка экспорта", str(e))