# views/project_schedule_tab.py
import json
from datetime import date, timedelta

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView,
    QPushButton, QLineEdit, QLabel, QHeaderView,
    QMessageBox, QDialog, QFormLayout, QComboBox,
    QDateEdit, QSpinBox, QCheckBox,
    QAbstractItemView, QFileDialog
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QDate
from PyQt6.QtGui import QColor, QBrush
from sqlalchemy.orm import Session

from models import Project, Task, Resource
from utils.excel_importer import (
    import_schedule_from_excel,
    import_schedule_rows,
    load_schedule_rows,
)
from widgets.gantt_chart import GanttChartWidget


# ──────────────────────────────────────────────────────────────────────────
# Модель таблицы: показывает строки Excel как есть
# ──────────────────────────────────────────────────────────────────────────

class ScheduleTableModel(QAbstractTableModel):
    def __init__(self):
        super().__init__()
        self.headers = []
        self.rows = []
        self.filtered_rows = []  # отфильтрованные
        self._filter_text = ""

    def set_data(self, headers, rows):
        self.beginResetModel()
        self.headers = headers
        self.rows = rows
        self._apply_filter()
        self.endResetModel()

    def set_filter(self, text: str):
        self.beginResetModel()
        self._filter_text = (text or "").strip().lower()
        self._apply_filter()
        self.endResetModel()

    def _apply_filter(self):
        if not self._filter_text:
            self.filtered_rows = list(self.rows)
            return
        t = self._filter_text
        self.filtered_rows = [
            row for row in self.rows
            if any(t in str(v).lower() for v in row if v is not None)
        ]

    def rowCount(self, parent=QModelIndex()):
        return len(self.filtered_rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return str(self.headers[section]) if 0 <= section < len(self.headers) else None
        if orientation == Qt.Orientation.Vertical and role == Qt.ItemDataRole.DisplayRole:
            return str(section + 1)
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None
        row = self.filtered_rows[index.row()]
        col = index.column()
        if 0 <= col < len(row):
            v = row[col]
            return "" if v is None else str(v)
        return None


# ──────────────────────────────────────────────────────────────────────────
# Модель задач (для Ганта)
# ──────────────────────────────────────────────────────────────────────────

class TasksTableModel(QAbstractTableModel):
    """Модель таблицы задач графика (для Ганта)."""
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
        self.tasks = (
            self.db.query(Task)
            .filter(Task.project_id == self.project.id)
            .order_by(Task.sort_order, Task.id)
            .all()
        )
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self.tasks)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None


# ──────────────────────────────────────────────────────────────────────────
# Диалог задачи (оставлен как был)
# ──────────────────────────────────────────────────────────────────────────

class TaskDialog(QDialog):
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
            for r in self.db.query(Resource).all():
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
                self.dt_start.setDate(QDate(
                    self.task.start_date.year,
                    self.task.start_date.month,
                    self.task.start_date.day
                ))
            if self.task.end_date:
                self.dt_end.setDate(QDate(
                    self.task.end_date.year,
                    self.task.end_date.month,
                    self.task.end_date.day
                ))
            self.spn_progress.setValue(self.task.progress or 0)
            self.chk_milestone.setChecked(self.task.is_milestone or False)


# ──────────────────────────────────────────────────────────────────────────
# Вкладка «График проекта»
# ──────────────────────────────────────────────────────────────────────────

class ProjectScheduleTab(QWidget):
    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self._init_ui()
        self._reload()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("<h3>📅 График работ проекта</h3>"))

        # Фильтр
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("🔍 Фильтр:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по любой колонке...")
        self.search_input.textChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.search_input)
        layout.addLayout(filter_layout)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить задачу")
        self.btn_add_template = QPushButton("📋 Заполнить из шаблона")
        self.btn_edit = QPushButton("✏ Редактировать")
        self.btn_delete = QPushButton("🗑 Удалить")
        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_import = QPushButton("📥 Импорт из Excel (.xlsx / .xlsm)")
        self.btn_open_gantt = QPushButton("📊 Открыть диаграмму Ганта")

        self.btn_open_gantt.setStyleSheet(
            "background-color: #3b82f6; color: white; font-weight: bold;"
        )
        for btn in (self.btn_add, self.btn_add_template, self.btn_edit,
                    self.btn_delete, self.btn_refresh):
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

        # Таблица: показывает импортированный Excel как есть
        self.model = ScheduleTableModel()
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        # Гант (скрыт, показывается в отдельном окне)
        self.gantt = GanttChartWidget()
        self.gantt.setStyleSheet("background-color: #ffffff;")

    def _apply_filter(self):
        self.model.set_filter(self.search_input.text())

    def _reload(self):
        headers, rows = load_schedule_rows(self.project.id, self.db)
        self.model.set_data(headers, rows)

    def _add_task(self):
        dlg = TaskDialog(self, db=self.db)
        if dlg.exec():
            assignee_id = dlg.cmb_assignee.currentData()
            start = dlg.dt_start.date().toPyDate()
            end = dlg.dt_end.date().toPyDate()
            task = Task(
                project_id=self.project.id,
                phase=dlg.cmb_phase.currentText().strip(),
                name=dlg.edt_name.text().strip(),
                assignee_id=assignee_id,
                start_date=start,
                end_date=end,
                planned_start=start,
                planned_end=end,
                progress=dlg.spn_progress.value(),
                is_milestone=dlg.chk_milestone.isChecked(),
            )
            self.db.add(task)
            try:
                self.db.commit()
            except Exception as e:
                self.db.rollback()
                QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить задачу:\n{e}")
                return
            self._reload()

    def _edit_task(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "Внимание", "Выберите задачу")
            return
        QMessageBox.information(self, "Инфо", "Редактирование доступно для задач, созданных вручную.")
        # (оставьте старую реализацию, если нужно — она работала с TasksTableModel)

    def _delete_task(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        QMessageBox.information(self, "Инфо", "Удаление доступно для задач, созданных вручную.")

    def _fill_from_template(self):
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
            ("РКД", "Разработка рабочей конструкторской документации", 240, True, "Проектирование"),
            ("Закупка", "Закупка оборудования и материалов", 200, False, "Закупка"),
            ("Изготовление", "Изготовление оборудования", 280, False, "Изготовление"),
            ("Испытания", "Приёмо-сдаточные испытания", 10, True, "Испытания"),
            ("Отгрузка", "Упаковка и отгрузка заказчику", 10, True, "Отгрузка"),
        ]
        for phase, name, duration, is_milestone, phase_cat in template:
            task_start = start
            task_end = start + timedelta(days=duration)
            start = task_end
            self.db.add(Task(
                project_id=self.project.id,
                phase=phase_cat,
                name=name,
                start_date=task_start,
                end_date=task_end,
                planned_start=task_start,
                planned_end=task_end,
                progress=0,
                is_milestone=is_milestone,
            ))
        self.db.commit()
        self._reload()
        QMessageBox.information(self, "Готово", f"Добавлено {len(template)} типовых этапов")

    def _import_schedule(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл графика", "", "Excel (*.xlsx *.xlsm)"
        )
        if not file_path:
            return

        # 1. Сохраняем строки как есть (для таблицы)
        stats_rows = import_schedule_rows(file_path, self.project.id, self.db)

        # 2. Пытаемся создать Task (для Ганта) — та же логика, что была в import_schedule_from_excel
        stats_tasks = import_schedule_from_excel(file_path, self.project.id, self.db)

        errors = stats_rows["errors"] + stats_tasks["errors"]
        if errors:
            QMessageBox.warning(
                self, "Импорт завершён с предупреждениями",
                f"Строк: {stats_rows['rows']}\nЗадач: {stats_tasks['tasks']}\n\n"
                + "\n".join(errors)
            )
        else:
            QMessageBox.information(
                self, "Успех",
                f"Строк: {stats_rows['rows']}\nЗадач для Ганта: {stats_tasks['tasks']}"
            )

        self._reload()

    def _show_gantt_window(self):
        tasks = (
            self.db.query(Task)
            .filter(Task.project_id == self.project.id)
            .all()
        )
        if not tasks:
            QMessageBox.information(
                self, "Гант",
                "Нет задач с датами для отображения. "
                "Импортируйте график с колонками дат или добавьте задачи вручную."
            )
            return
        from views.project_gantt_window import ProjectGanttWindow
        dlg = ProjectGanttWindow(self.project, self.db, self)
        dlg.exec()