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
        self.date_axis = pg.DateAxisItem(orientation='bottom')
        self.plot.setAxisItems({'bottom': self.date_axis})

        layout.addWidget(self.plot)

    def update_tasks(self, tasks):
        """Обновляет диаграмму по списку задач."""
        self.plot.clear()

        if not tasks:
            return

        # Эпоха для конвертации дат в timestamp
        epoch = date(1970, 1, 1)

        y_positions = []
        bars = []
        colors = []
        labels = []

        for i, task in enumerate(tasks):
            if not task.start_date or not task.end_date:
                continue

            # Конвертируем даты в timestamp
            x0 = (task.start_date - epoch).total_seconds()
            x1 = (task.end_date - epoch).total_seconds()
            width = x1 - x0

            y_positions.append(i)
            bars.append((x0, width))

            # Цвет по статусу
            from datetime import date as date_cls
            today = date_cls.today()
            if task.progress == 100:
                colors.append((100, 200, 100, 200))  # Зелёный — завершена
            elif task.end_date < today:
                colors.append((230, 100, 100, 220))  # Красный — просрочена
            elif task.is_milestone:
                colors.append((100, 150, 230, 220))  # Синий — веха
            else:
                colors.append((250, 200, 100, 200))  # Жёлтый — в работе

            labels.append(task.name)

        if not bars:
            return

        # Рисуем бары
        x_vals = [b[0] for b in bars]
        widths = [b[1] for b in bars]

        bg = pg.BarGraphItem(
            x0=x_vals,
            y=y_positions,
            height=0.6,
            width=widths,
            brushes=colors
        )
        self.plot.addItem(bg)

        # Подписи задач слева
        self.plot.setYRange(-0.5, len(tasks) - 0.5)
        y_ticks = [(i, labels[i]) for i in range(len(labels))]
        self.plot.getAxis('left').setTicks([y_ticks])

        # Добавляем вертикальную линию "сегодня"
        today_ts = (date.today() - epoch).total_seconds()
        today_line = pg.InfiniteLine(
            pos=today_ts,
            angle=90,
            movable=False,
            pen=pg.mkPen('r', width=2, style=pg.QtCore.Qt.PenStyle.DashLine)
        )
        self.plot.addItem(today_line)

        # Подсказки при наведении
        self.plot.setToolTip("Красная линия — сегодня")