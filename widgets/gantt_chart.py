# widgets/gantt_chart.py
from datetime import date, datetime, time, timedelta

import pyqtgraph as pg
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QVBoxLayout


class GanttChartWidget(QWidget):
    """Интерактивная диаграмма Ганта с читаемыми датами."""

    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.date_axis = pg.DateAxisItem(orientation="bottom")
        self.plot = pg.PlotWidget(axisItems={"bottom": self.date_axis})
        self.plot.setBackground("w")
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.setLabel("bottom", "Дата")
        self.plot.setLabel("left", "Задачи")

        layout.addWidget(self.plot)

        vb = self.plot.getViewBox()
        vb.setMouseMode(pg.ViewBox.PanMode)  # перетаскивание
        vb.setMouseEnabled(x=True, y=True)
        self.plot.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)

    @staticmethod
    def _ts(value) -> float:
        """date/datetime → секунды с 1970-01-01."""
        if isinstance(value, datetime):
            return value.timestamp()
        return datetime.combine(value, time()).timestamp()

    def update_tasks(self, tasks):
        """Отображает план, прогноз и факт."""
        self.plot.clear()
        if not tasks:
            return

        labels = []
        min_ts = None
        max_ts = None

        for row, task in enumerate(tasks):
            y = len(tasks) - row - 1

            label = (
                f"{task.node_code} {task.name}"
                if getattr(task, "node_code", None)
                else task.name
            )
            labels.append((y, label))

            # Fallback: если planned_* пустые — берём start_date/end_date
            planned_start = task.planned_start or task.start_date
            planned_end = task.planned_end or task.end_date

            periods = [
                (planned_start, planned_end, y + 0.23, (65, 135, 210, 210)),
                (task.forecast_start, task.forecast_end, y, (240, 165, 65, 220)),
                (task.fact_start, task.fact_end, y - 0.23, (65, 165, 105, 220)),
            ]

            for start, end, bar_y, color in periods:
                if not start or not end:
                    continue
                if end < start:
                    start, end = end, start

                x0 = self._ts(start)
                # Включаем последний день
                x1 = self._ts(end + timedelta(days=1))
                width = max(x1 - x0, 24 * 60 * 60)

                bar = pg.BarGraphItem(
                    x0=[x0],
                    y=[bar_y],
                    height=0.19,
                    width=[width],
                    brushes=[color],
                )
                self.plot.addItem(bar)

                min_ts = x0 if min_ts is None else min(min_ts, x0)
                max_ts = x1 if max_ts is None else max(max_ts, x1)

        self.plot.getAxis("left").setTicks([labels])
        self.plot.setYRange(-0.6, len(tasks) - 0.4)

        # Красная линия «сегодня»
        today_ts = self._ts(date.today())
        today_line = pg.InfiniteLine(
            pos=today_ts,
            angle=90,
            movable=False,
            pen=pg.mkPen("r", width=2, style=Qt.PenStyle.DashLine),
        )
        self.plot.addItem(today_line)

        # Диапазон X: по фактическим датам, иначе — вокруг сегодня
        if min_ts is not None and max_ts is not None:
            pad = max((max_ts - min_ts) * 0.05, 24 * 60 * 60)
            self.plot.setXRange(min_ts - pad, max_ts + pad, padding=0)
        else:
            self.plot.setXRange(
                today_ts - 30 * 24 * 60 * 60,
                today_ts + 30 * 24 * 60 * 60,
                padding=0,
            )

        # Поворачиваем подписи оси X, чтобы не налезали
        try:
            self.date_axis.setStyle(tickTextAngle=-45, tickTextOffset=10)
        except Exception:
            # В разных версиях pyqtgraph API отличается — игнорируем
            pass

        self.plot.setToolTip(
            "Синий — план\n"
            "Оранжевый — прогноз\n"
            "Зелёный — факт\n"
            "Красная линия — сегодня"
        )