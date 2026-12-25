# views/resource_matrix_view.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel, QPushButton,
    QMessageBox, QComboBox, QGroupBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush
from sqlalchemy.orm import Session
from datetime import date, timedelta
import numpy as np

from models import Resource, Task, Project
from database import SessionLocal


class ResourceMatrixView(QWidget):
    """Матрица ресурсов — тепловая карта загрузки сотрудников."""

    # Пороги загрузки (часов в неделю)
    OVERLOAD_THRESHOLD = 40  # > 40 часов = перегруз (красный)
    UNDERLOAD_THRESHOLD = 20  # < 20 часов = простой (зеленый)

    def __init__(self):
        super().__init__()
        self.db: Session = SessionLocal()
        self._init_ui()
        self._refresh()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)

        # Заголовок
        header = QHBoxLayout()
        title = QLabel("<h1>🔥 Матрица ресурсов</h1>")
        header.addWidget(title)
        header.addStretch()

        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_refresh.setStyleSheet("padding: 10px 20px;")
        self.btn_refresh.clicked.connect(self._refresh)
        header.addWidget(self.btn_refresh)

        layout.addLayout(header)

        # Легенда
        legend_group = QGroupBox("Легенда")
        legend_layout = QHBoxLayout()
        legend_layout.addWidget(QLabel("🟥 Перегруз (>40 ч/нед)"))
        legend_layout.addWidget(QLabel("🟨 Норма (20-40 ч/нед)"))
        legend_layout.addWidget(QLabel("🟩 Простой (<20 ч/нед)"))
        legend_layout.addWidget(QLabel("⬜ Нет задач"))
        legend_group.setLayout(legend_layout)
        layout.addWidget(legend_group)

        # Фильтр по периоду
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Период:"))
        self.cmb_period = QComboBox()
        self.cmb_period.addItems([
            "Ближайшие 8 недель",
            "Ближайшие 12 недель",
            "Ближайшие 6 месяцев"
        ])
        self.cmb_period.currentIndexChanged.connect(self._refresh)
        filter_layout.addWidget(self.cmb_period)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Таблица-матрица
        self.matrix_table = QTableWidget()
        self.matrix_table.setStyleSheet(
            """
            QTableWidget {
                font-size: 11px;
                gridline-color: #bdc3c7;
            }
            QTableWidget::item {
                padding: 8px;
                text-align: center;
            }
            QHeaderView::section {
                background-color: #34495e;
                color: white;
                padding: 8px;
                font-weight: bold;
            }
        """
        )
        self.matrix_table.cellClicked.connect(self._on_cell_clicked)
        layout.addWidget(self.matrix_table)

        # Информация о выбранной ячейке
        self.lbl_info = QLabel("Кликните на ячейку, чтобы увидеть задачи сотрудника")
        self.lbl_info.setStyleSheet(
            "font-size: 12px; padding: 10px; background-color: #ecf0f1;"
        )
        self.lbl_info.setWordWrap(True)
        layout.addWidget(self.lbl_info)

    def _refresh(self):
        """Пересчитывает матрицу загрузки."""
        # Определяем период
        period_map = {0: 8, 1: 12, 2: 24}
        weeks_count = period_map.get(self.cmb_period.currentIndex(), 8)

        # Получаем всех сотрудников
        resources = self.db.query(Resource).all()
        if not resources:
            self.matrix_table.setRowCount(0)
            return

        # Генерируем недели
        today = date.today()
        weeks = []
        for i in range(weeks_count):
            week_start = today + timedelta(weeks=i)
            week_start = week_start - timedelta(
                days=week_start.weekday()
            )  # Понедельник
            week_end = week_start + timedelta(days=6)
            weeks.append((week_start, week_end))

        # Настраиваем таблицу
        self.matrix_table.setColumnCount(len(weeks) + 1)
        self.matrix_table.setRowCount(len(resources))

        # Заголовки
        headers = ["Сотрудник"] + [f"{w[0].strftime('%d.%m')}-{w[1].strftime('%d.%m')}"
            for w in weeks]
        self.matrix_table.setHorizontalHeaderLabels(headers)
        self.matrix_table.setVerticalHeaderLabels([r.full_name for r in resources])

        # Заполняем данные
        for row_idx, resource in enumerate(resources):
            # Первая колонка — ФИО
            item = QTableWidgetItem(resource.full_name)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.matrix_table.setItem(row_idx, 0, item)

            # Остальные колонки — часы по неделям
            for col_idx, (week_start, week_end) in enumerate(weeks, start=1):
                hours = self._calc_week_hours(resource.id, week_start, week_end)

                item = QTableWidgetItem(f"{hours:.0f}ч")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                # Сохраняем данные для клика
                item.setData(
                    Qt.ItemDataRole.UserRole, {
                        'resource_id': resource.id,
                        'resource_name': resource.full_name,
                        'week_start': week_start,
                        'week_end': week_end,
                        'hours': hours
                    }
                )

                # Подсветка
                if hours == 0:
                    item.setBackground(QBrush(QColor(240, 240, 240)))  # Серый
                elif hours > self.OVERLOAD_THRESHOLD:
                    item.setBackground(QBrush(QColor(255, 150, 150)))  # Красный
                elif hours < self.UNDERLOAD_THRESHOLD:
                    item.setBackground(QBrush(QColor(255, 245, 150)))  # Жёлтый
                else:
                    item.setBackground(QBrush(QColor(150, 255, 150)))  # Зелёный

                self.matrix_table.setItem(row_idx, col_idx, item)

        # Настройка ширины колонок
        self.matrix_table.horizontalHeader().setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents
        )
        for i in range(1, len(weeks) + 1):
            self.matrix_table.setColumnWidth(i, 80)

    def _calc_week_hours(
        self,
        resource_id: int,
        week_start: date,
        week_end: date
    ) -> float:
        """Рассчитывает часы загрузки сотрудника за неделю."""
        # Находим все задачи сотрудника, которые пересекаются с этой неделей
        tasks = self.db.query(Task).filter(
            Task.assignee_id == resource_id,
            Task.start_date <= week_end,
            Task.end_date >= week_start
        ).all()

        total_hours = 0
        for task in tasks:
            if task.start_date is None or task.end_date is None:
                continue # Пропускаем задачи без дат

            # Рассчитываем, сколько дней задачи попадает в эту неделю
            overlap_start = max(task.start_date, week_start)
            overlap_end = min(task.end_date, week_end)
            overlap_days = (overlap_end - overlap_start).days + 1

            if overlap_days <= 0:
                continue

            # Длительность задачи в днях
            task_duration = (task.end_date - task.start_date).days + 1
            if task_duration == 0:
                continue

            # Распределяем часы задачи пропорционально дням в неделе
            # Предполагаем, что задача = 8 часов в день
            daily_hours = 8
            total_hours += overlap_days * daily_hours

        return total_hours

    def _on_cell_clicked(self, row, col):
        """Обработка клика на ячейку — показывает задачи сотрудника."""
        if col == 0:
            return  # Клик на ФИО — игнорируем

        item = self.matrix_table.item(row, col)
        if not item:
            return

        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return

        resource_id = data['resource_id']
        resource_name = data['resource_name']
        week_start = data['week_start']
        week_end = data['week_end']
        hours = data['hours']

        # Находим задачи
        tasks = self.db.query(Task).filter(
            Task.assignee_id == resource_id,
            Task.start_date <= week_end,
            Task.end_date >= week_start
        ).all()

        # Формируем текст
        text = f"<b>👤 {resource_name}</b><br>"
        text += f"<b>📅 Неделя:</b> {week_start.strftime('%d.%m.%Y')} — {week_end.strftime('%d.%m.%Y')}<br>"
        text += f"<b>⏱ Загрузка:</b> {hours:.0f} часов<br><br>"

        if tasks:
            text += "<b>📋 Задачи:</b><br>"
            for task in tasks:
                progress = f" ({task.progress}%)" if task.progress else ""
                text += f"• {task.name}{progress}<br>"
                text += f"  &nbsp;&nbsp;&nbsp;{task.start_date.strftime('%d.%m')} — {task.end_date.strftime('%d.%m')}<br>"
        else:
            text += "<i>Нет задач на эту неделю</i>"

        self.lbl_info.setText(text)