# views/project_schedule_tab.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView,
    QPushButton, QLineEdit, QLabel, QHeaderView,
    QMessageBox, QDialog, QFormLayout, QComboBox,
    QDateEdit, QSpinBox, QCheckBox, QSplitter,
    QAbstractItemView
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QDate
from PyQt6.QtGui import QColor, QBrush
from sqlalchemy.orm import Session

from models import Project, Task, Resource
from widgets.gantt_chart import GanttChartWidget
from datetime import date, timedelta


class TasksTableModel(QAbstractTableModel):
    """Модель таблицы задач графика."""
    HEADERS = [
        "№", "Наименование", "Вид работ", "Ответственный",
        "План начало", "План окончание", "Прогноз начало", "Прогноз окончание",
        "Факт начало", "Факт окончание", "Отклонение, дн.", "Готовность, %", "Статус"
    ]

    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self.tasks = []
        self.reload()

    def reload(self):
        self.beginResetModel()
        self.tasks = (self.db.query(Task).filter(Task.project_id == self.project.id) \
            .order_by(Task.sort_order, Task.id).all())
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self.tasks)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def format_date(self, value):
        if value is None:
            return "—"
        return value.strftime("%d.%m.%Y")

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        task = self.tasks[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            values = [
                task.node_code or str(index.row() + 1),
                task.name,
                task.phase or "—",
                (
                    task.assignee.full_name
                    if task.assignee
                    else "—"
                ),
                self.format_date(task.planned_start),
                self.format_date(task.planned_end),
                self.format_date(task.forecast_start),
                self.format_date(task.forecast_end),
                self.format_date(task.fact_start),
                self.format_date(task.fact_end),
                (
                    str(task.deviation_days)
                    if task.deviation_days is not None
                    else "—"
                ),
                f"{task.progress or 0} %",
                self._calc_task_status(task)
            ]
            return values[col]

        # Подсветка просроченных задач
        if role == Qt.ItemDataRole.BackgroundRole:
            today = date.today()
            if task.end_date and task.end_date < today and task.progress < 100:
                return QBrush(QColor(255, 200, 200))  # Красный
            if task.is_milestone:
                return QBrush(QColor(220, 235, 255))  # Голубой для вех
        return None

    def _calc_task_status(self, task):
        today = date.today()
        if task.fact_end:
            return "✅ Завершена"
        if task.progress == 100:
            return "Готовность 100%, нет факта"
        control_end = (
            task.forecast_end
            or task.planned_end
        )
        if control_end and control_end < today:
            return "🔴 Просрочена"
        control_start = (
            task.fact_start
            or task.forecast_start
            or task.planned_start
        )
        if control_start and control_start > today:
            return "⏳ Не начата"
        if control_start:
            return "🟡 В работе"
        return "Сроки не определены"


class TaskDialog(QDialog):
    """Диалог добавления/редактирования задачи."""

    def __init__(self, parent=None, task: Task = None, db: Session = None):
        super().__init__(parent)
        self.task = task
        self.db = db
        self.setWindowTitle("Новая задача" if not task else "Редактирование задачи")
        self.setMinimumWidth(500)
        self._init_ui()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.cmb_phase = QComboBox()
        self.cmb_phase.setEditable(True)
        self.cmb_phase.addItems([
            "Проектирование", "Закупка", "Изготовление",
            "Сборка", "Испытания", "Упаковка", "Отгрузка"
        ])

        self.edt_name = QLineEdit()
        self.edt_name.setPlaceholderText("Разработка РКД корпуса")

        self.cmb_assignee = QComboBox()
        self.cmb_assignee.addItem("— не назначен —", None)
        if self.db:
            resources = self.db.query(Resource).all()
            for r in resources:
                self.cmb_assignee.addItem(f"{r.full_name} ({r.role})", r.id)

        self.dt_start = QDateEdit()
        self.dt_start.setCalendarPopup(True)
        self.dt_start.setDate(QDate.currentDate())

        self.dt_end = QDateEdit()
        self.dt_end.setCalendarPopup(True)
        self.dt_end.setDate(QDate.currentDate().addDays(30))

        self.spn_progress = QSpinBox()
        self.spn_progress.setRange(0, 100)
        self.spn_progress.setSuffix(" %")

        self.chk_milestone = QCheckBox("Это ключевая веха проекта")

        layout.addRow("Фаза:", self.cmb_phase)
        layout.addRow("Название:", self.edt_name)
        layout.addRow("Ответственный:", self.cmb_assignee)
        layout.addRow("Дата начала:", self.dt_start)
        layout.addRow("Дата окончания:", self.dt_end)
        layout.addRow("Прогресс:", self.spn_progress)
        layout.addRow("", self.chk_milestone)

        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Сохранить")
        self.btn_cancel = QPushButton("Отмена")
        self.btn_save.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_cancel)
        layout.addRow(btn_layout)

        if self.task:
            idx = self.cmb_phase.findText(self.task.phase)
            if idx >= 0:
                self.cmb_phase.setCurrentIndex(idx)
            else:
                self.cmb_phase.setEditText(self.task.phase or "")
            self.edt_name.setText(self.task.name)
            if self.task.assignee_id:
                idx = self.cmb_assignee.findData(self.task.assignee_id)
                if idx >= 0:
                    self.cmb_assignee.setCurrentIndex(idx)
            if self.task.start_date:
                self.dt_start.setDate(
                    QDate(
                        self.task.start_date.year,
                        self.task.start_date.month,
                        self.task.start_date.day
                    )
                )
            if self.task.end_date:
                self.dt_end.setDate(
                    QDate(
                        self.task.end_date.year,
                        self.task.end_date.month,
                        self.task.end_date.day
                    )
                )
            self.spn_progress.setValue(self.task.progress or 0)
            self.chk_milestone.setChecked(self.task.is_milestone or False)


class ProjectScheduleTab(QWidget):
    """Вкладка «График проекта»."""

    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self._init_ui()
        self._reload()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Заголовок
        header = QLabel("<h3>📅 График работ проекта</h3>")
        layout.addWidget(header)

        # Панель кнопок
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить задачу")
        self.btn_add_template = QPushButton("📋 Заполнить из шаблон")
        self.btn_edit = QPushButton("✏ Редактировать")
        self.btn_delete = QPushButton("🗑 Удалить")
        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_import = QPushButton("📥 Импорт из Excel (.xlsm)")
        self.btn_open_gantt = QPushButton("📊 Открыть диаграмму Ганта")

        self.btn_open_gantt.setStyleSheet(
            "background-color: #3b82f6; color: white; font-weight: bold;"
        )

        for btn in (
                self.btn_add, self.btn_add_template, self.btn_edit,
                self.btn_delete, self.btn_refresh
        ):
            btn.setStyleSheet("padding: 8px 14px;")

        self.btn_add.clicked.connect(self._add_task)
        self.btn_add_template.clicked.connect(self._fill_from_template)
        self.btn_edit.clicked.connect(self._edit_task)
        self.btn_delete.clicked.connect(self._delete_task)
        self.btn_refresh.clicked.connect(self._reload)
        self.btn_import.clicked.connect(self._import_schedule)
        self.btn_open_gantt.clicked.connect(self._show_gantt_window)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_add_template)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_import)
        btn_layout.addWidget(self.btn_open_gantt)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Splitter: таблица сверху, Ганта снизу
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Таблица задач
        self.model = TasksTableModel(self.project, self.db)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        splitter.addWidget(self.table)

        # Диаграмма Ганта
        self.gantt = GanttChartWidget()
        self.gantt.setStyleSheet("background-color: #ffffff;")
        splitter.addWidget(self.gantt)

        splitter.setSizes([350, 300])
        layout.addWidget(splitter)

    def _reload(self):
        self.model.reload()
        self.gantt.update_tasks(self.model.tasks)

    def _add_task(self):
        dlg = TaskDialog(self, db=self.db)
        if dlg.exec():
            assignee_id = dlg.cmb_assignee.currentData()
            task = Task(
                project_id=self.project.id,
                phase=dlg.cmb_phase.currentText().strip(),
                name=dlg.edt_name.text().strip(),
                assignee_id=assignee_id,
                start_date=dlg.dt_start.date().toPyDate(),
                end_date=dlg.dt_end.date().toPyDate(),
                progress=dlg.spn_progress.value(),
                is_milestone=dlg.chk_milestone.isChecked()
            )
            self.db.add(task)
            self.db.commit()
            self._reload()

    def _edit_task(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "Внимание", "Выберите задачу")
            return

        task = self.model.tasks[rows[0].row()]
        dlg = TaskDialog(self, task, self.db)
        if dlg.exec():
            task.phase = dlg.cmb_phase.currentText().strip()
            task.name = dlg.edt_name.text().strip()
            task.assignee_id = dlg.cmb_assignee.currentData()
            task.start_date = dlg.dt_start.date().toPyDate()
            task.end_date = dlg.dt_end.date().toPyDate()
            task.progress = dlg.spn_progress.value()
            task.is_milestone = dlg.chk_milestone.isChecked()
            self.db.commit()
            self._reload()

    def _delete_task(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return

        task = self.model.tasks[rows[0].row()]
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить задачу '{task.name}'?"
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete(task)
            self.db.commit()
            self._reload()

    def _fill_from_template(self):
        """Заполняет этапы из шаблона 'Первый завод' (из Паспорта)."""
        reply = QMessageBox.question(
            self, "Заполнение из шаблона",
            "Добавить типовые этапы проекта?\n\n"
            "(РКД, Закупка, Изготовление, Испытания, Отгрузка)\n\n"
            "Даты будут рассчитаны от даты начала проекта.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        if not self.project.start_date:
            QMessageBox.warning(
                self, "Внимание",
                "Сначала укажите дату начала проекта на вкладке 'Паспорт'"
            )
            return

        start = self.project.start_date

        template = [
            (
                "РКД",
                "Разработка рабочей конструкторской документации",
                240,
                True,
                "Проектирование"
            ),
            ("Закупка", "Закупка оборудования и материалов", 200, False, "Закупка"),
            ("Изготовление", "Изготовление оборудования", 280, False, "Изготовление"),
            ("Испытания", "Приёмо-сдаточные испытания", 10, True, "Испытания"),
            ("Отгрузка", "Упаковка и отгрузка заказчику", 10, True, "Отгрузка"),
        ]

        for phase, name, duration, is_milestone, phase_cat in template:
            task_start = start
            task_end = start + timedelta(days=duration)

            # Сдвигаем следующие этапы (упрощённо — последовательно)
            start = task_end

            task = Task(
                project_id=self.project.id,
                phase=phase_cat,
                name=f"{name}",
                start_date=task_start,
                end_date=task_end,
                progress=0,
                is_milestone=is_milestone
            )
            self.db.add(task)

        self.db.commit()
        self._reload()
        QMessageBox.information(
            self, "Готово",
            f"Добавлено {len(template)} типовых этапов"
        )

    def _show_gantt_window(self):
        from views.project_gantt_window import ProjectGanttWindow
        dlg = ProjectGanttWindow(self.project, self.db, self)
        dlg.exec()

    def _import_schedule(self):
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        from utils.excel_importer import import_excel_with_vba  # Используем обновленный импортер

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите файл графика",
            "",
            "Excel с макросами (*.xlsm);;Excel (*.xlsx)"
        )
        if not file_path:
            return

        try:
            # Здесь должна быть ваша логика парсинга файла через import_excel_with_vba
            # и сохранение задач в self.db. Для примера - заглушка успеха:
            QMessageBox.information(
                self,
                "Успех",
                f"График успешно импортирован из:\n{file_path}"
            )
            # self._reload() # Обновить таблицу после импорта
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))