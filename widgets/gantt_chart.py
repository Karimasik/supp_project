# widgets/gantt_chart.py
from PyQt6.QtWidgets import QWidget, QVBoxLayout
import pyqtgraph as pg
from datetime import date, timedelta
import numpy as np


class GanttChartWidget(QWidget):
    """Интерактивная диаграмма Ганта."""

    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Создаём график
        self.plot = pg.PlotWidget()
        self.plot.setBackground('w')
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.setLabel('bottom', 'Время')
        self.plot.setLabel('left', 'Задачи')

        # Настройка оси X для дат
        self.date_axis = pg.DateAxisItem(orientation="bottom")
        self.plot = pg.PlotWidget(axisItems = {'bottom': self.date_axis})

        layout.addWidget(self.plot)

    def update_tasks(self, tasks):
        """Отображает план, прогноз и факт."""
        self.plot.clear()
        if not tasks:
            return
        epoch = date(1970, 1, 1)
        def timestamp(value):
            return (
                    value - epoch
            ).total_seconds()

        labels = []

        for row, task in enumerate(tasks):

            y = len(tasks) - row - 1

            label = (
                f"{task.node_code} {task.name}"
                if task.node_code
                else task.name
            )

            labels.append((y, label))

            periods = [(task.planned_start, task.planned_end, y + 0.23, (65, 135, 210, 210)),
                (
                    task.forecast_start,
                    task.forecast_end,
                    y,
                    (240, 165, 65, 220)
                ),
                (
                    task.fact_start,
                    task.fact_end,
                    y - 0.23,
                    (65, 165, 105, 220)
                ),
            ]

            for start, end, bar_y, color in periods:

                if not start or not end:
                    continue

                if end < start:
                    continue

                x0 = timestamp(start)

                # Включаем последний день.
                x1 = timestamp(end + timedelta(days=1))

                width = max(
                    x1 - x0,
                    24 * 60 * 60
                )

                bar = pg.BarGraphItem(
                    x0=[x0],
                    y=[bar_y],
                    height=0.19,
                    width=[width],
                    brushes=[color]
                )

                self.plot.addItem(bar)

        self.plot.getAxis("left").setTicks([labels])

        self.plot.setYRange(
            -0.6,
            len(tasks) - 0.4
        )

        today_ts = timestamp(date.today())

        today_line = pg.InfiniteLine(
            pos=today_ts,
            angle=90,
            movable=False,
            pen=pg.mkPen(
                "r",
                width=2,
                style=pg.QtCore.Qt.PenStyle.DashLine
            )
        )

        self.plot.addItem(today_line)

        self.plot.setToolTip(
            "Синий — план\n"
            "Оранжевый — прогноз\n"
            "Зелёный — факт\n"
            "Красная линия — сегодня"
        )