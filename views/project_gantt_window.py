# views/project_gantt_window.py
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QComboBox,
    QLabel, QPushButton, QHeaderView
)
from PyQt6.QtCore import Qt, QDate
import pyqtgraph as pg
from datetime import date


class ProjectGanttWindow(QDialog):
    def __init__(self, project, db, parent=None):
        super().__init__(parent)
        self.project = project
        self.db = db
        self.setWindowTitle(f"📊 Диаграмма Ганта: {project.name}")
        self.setWindowFlags(
            self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.setSizeGripEnabled(True)
        self.setMinimumSize(1000, 600)
        self._init_ui()
        self._draw_gantt("all")

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Панель управления
        control_layout = QHBoxLayout()
        control_layout.addWidget(QLabel("<b>Режим отображения:</b>"))
        self.cmb_filter = QComboBox()
        self.cmb_filter.addItems([
            "Все даты",
            "Только План",
            "Только Прогноз",
            "Только Факт"
        ])
        self.cmb_filter.currentIndexChanged.connect(self._on_filter_changed)
        control_layout.addWidget(self.cmb_filter)
        control_layout.addStretch()

        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(self.accept)
        control_layout.addWidget(btn_close)
        layout.addLayout(control_layout)

        # График
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('#ffffff')
        self.plot_widget.setMouseEnabled(x=False, y=False)  # Отключаем зум колесом
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.date_axis = pg.DateAxisItem(orientation='bottom')
        self.plot_widget.setAxisItems({'bottom': self.date_axis})
        layout.addWidget(self.plot_widget)

    def _on_filter_changed(self):
        mapping = {0: "all", 1: "plan", 2: "forecast", 3: "fact"}
        mode = mapping.get(self.cmb_filter.currentIndex(), "all")
        self._draw_gantt(mode)

    def _draw_gantt(self, mode):
        self.plot_widget.clear()
        epoch = date(1970, 1, 1)
        y_positions = []
        bars = []
        widths = []
        colors = []
        labels = []

        # Сортируем задачи по дате начала
        tasks = sorted(
            [t for t in self.project.tasks if t.name],
            key=lambda x: x.effective_start or date.today()
        )

        for i, task in enumerate(tasks):
            start_date = None
            end_date = None

            if mode == "all" or mode == "plan":
                start_date = start_date or task.planned_start
                end_date = end_date or task.planned_end
            if mode == "all" or mode == "forecast":
                start_date = start_date or task.forecast_start
                end_date = end_date or task.forecast_end
            if mode == "all" or mode == "fact":
                start_date = start_date or task.fact_start
                end_date = end_date or task.fact_end

            if not start_date or not end_date:
                continue

            x0 = (start_date - epoch).total_seconds()
            x1 = (end_date - epoch).total_seconds()

            y_positions.append(i)
            bars.append(x0)
            widths.append(x1 - x0)

            # Цвет в зависимости от типа (упрощенно: план-синий, прогноз-желтый, факт-зеленый)
            if mode == "plan":
                colors.append((59, 130, 246, 200))
            elif mode == "forecast":
                colors.append((245, 158, 11, 200))
            elif mode == "fact":
                colors.append((16, 185, 129, 200))
            else:
                colors.append((99, 102, 241, 200))  # Все - индиго

            labels.append(f"{task.name} ({task.progress or 0}%)")

        if not bars:
            self.plot_widget.addItem(
                pg.TextItem("Нет данных для отображения", color='#64748b')
            )
            return

        bg = pg.BarGraphItem(
            x0=bars,
            y=y_positions,
            height=0.6,
            width=widths,
            brushes=colors
        )
        self.plot_widget.addItem(bg)

        # Линия "Сегодня"
        today_ts = (date.today() - epoch).total_seconds()
        self.plot_widget.addItem(
            pg.InfiniteLine(
                pos=today_ts,
                angle=90,
                movable=False,
                pen=pg.mkPen('#ef4444', width=2, style=Qt.PenStyle.DashLine)
            )
        )

        # Настройка осей
        self.plot_widget.setYRange(-0.5, len(labels) - 0.5)
        y_ticks = [(i, labels[i]) for i in range(len(labels))]
        self.plot_widget.getAxis('left').setTicks([y_ticks])
        self.plot_widget.getAxis('left').setWidth(250)  # Место для длинных названий