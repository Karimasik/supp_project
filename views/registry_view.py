# views/registry_view.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView,
    QPushButton, QLineEdit, QHeaderView, QMessageBox,
    QDialog, QFormLayout, QComboBox, QDateEdit,
    QTextEdit, QLabel, QAbstractItemView, QFileDialog
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QDate
from PyQt6.QtGui import QColor, QBrush
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from models import Project, ProjectStatus, ProjectHealth
from database import SessionLocal
from views.project_detail_view import ProjectDetailView

from widgets.nullable_date_edit import NullableDateEdit

from models import ProjectType

def format_money(value):
    """Единое отображение денежных значений."""
    if value is None:
        return "—"

    return f"{value:,.2f}".replace(",", " ")


class ProjectsTableModel(QAbstractTableModel):
    """Модель реестра проектов с фильтрацией и сортировкой."""

    HEADERS = [
        "Шифр",
        "Название",
        "Заказчик",
        "ГИП",
        "Статус",
        "Состояние",
        "Начало",
        "Окончание",
        "Договор (₽)",
        "Остаток (₽)"
    ]

    def __init__(self, db: Session):
        super().__init__()
        self.db = db

        self.all_projects = []
        self.data_list = []

        self.search_text = ""
        self.status_filter = None
        self.health_filter = None

        self.sort_column = 0
        self.sort_order = Qt.SortOrder.AscendingOrder

        self.reload()

    def reload(self):
        """Повторно загружает данные и сохраняет активные фильтры."""
        self.beginResetModel()

        self.all_projects = (
            self.db.query(Project)
            .order_by(Project.id.desc())
            .all()
        )

        self._filter_data()
        self._sort_data()

        self.endResetModel()

    def set_filters(
        self,
        search_text="",
        status=None,
        health=None
    ):
        """Устанавливает критерии фильтрации."""
        self.beginResetModel()

        self.search_text = search_text.strip().lower()
        self.status_filter = status
        self.health_filter = health

        self._filter_data()
        self._sort_data()

        self.endResetModel()

    def _filter_data(self):
        """Формирует список проектов для отображения."""
        result = []

        for project in self.all_projects:

            searchable_text = " ".join([
                project.code or "",
                project.name or "",
                project.customer or "",
                project.end_customer or "",
                project.gip or ""
            ]).lower()

            if (
                self.search_text
                and self.search_text not in searchable_text
            ):
                continue

            if (
                self.status_filter is not None
                and project.status != self.status_filter
            ):
                continue

            if (
                self.health_filter is not None
                and project.health_color != self.health_filter
            ):
                continue

            result.append(project)

        self.data_list = result

    def _sort_data(self):
        """Сортирует данные по выбранному столбцу."""
        key_map = {
            0: lambda p: (p.code or "").lower(),
            1: lambda p: (p.name or "").lower(),
            2: lambda p: (p.customer or "").lower(),
            3: lambda p: (p.gip or "").lower(),
            4: lambda p: (
                p.status.value if p.status else ""
            ),
            5: lambda p: (
                p.health_color.value if p.health_color else ""
            ),
            6: lambda p: (
                p.start_date is not None,
                p.start_date
            ),
            7: lambda p: (
                p.end_date is not None,
                p.end_date
            ),
            8: lambda p: p.contract_sum or 0,
            9: lambda p: p.total_remaining or 0,
        }

        key_function = key_map.get(self.sort_column)

        if key_function:
            self.data_list.sort(
                key=key_function,
                reverse=(
                    self.sort_order
                    == Qt.SortOrder.DescendingOrder
                )
            )

    def sort(
        self,
        column,
        order=Qt.SortOrder.AscendingOrder
    ):
        """Сортировка при нажатии на заголовок таблицы."""
        self.beginResetModel()

        self.sort_column = column
        self.sort_order = order
        self._sort_data()

        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        if parent.isValid():
            return 0
        return len(self.data_list)

    def columnCount(self, parent=QModelIndex()):
        if parent.isValid():
            return 0
        return len(self.HEADERS)

    def headerData(
        self,
        section,
        orientation,
        role=Qt.ItemDataRole.DisplayRole
    ):
        if (
            orientation == Qt.Orientation.Horizontal
            and role == Qt.ItemDataRole.DisplayRole
            and 0 <= section < len(self.HEADERS)
        ):
            return self.HEADERS[section]
        return None

    def data(
        self,
        index,
        role=Qt.ItemDataRole.DisplayRole
    ):
        if not index.isValid():
            return None

        if not 0 <= index.row() < len(self.data_list):
            return None

        project = self.data_list[index.row()]
        column = index.column()

        if role == Qt.ItemDataRole.DisplayRole:

            values = [
                project.code or "—",
                project.name or "—",
                project.customer or "—",
                project.gip or "—",
                (
                    project.status.value
                    if project.status
                    else "—"
                ),
                (
                    project.health_color.value
                    if project.health_color
                    else "—"
                ),
                (
                    project.start_date.strftime("%d.%m.%Y")
                    if project.start_date
                    else "—"
                ),
                (
                    project.end_date.strftime("%d.%m.%Y")
                    if project.end_date
                    else "—"
                ),
                format_money(project.contract_sum),
                format_money(project.total_remaining),
            ]

            return values[column]

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if column in (8, 9):
                return (
                    Qt.AlignmentFlag.AlignRight
                    | Qt.AlignmentFlag.AlignVCenter
                )

        if role == Qt.ItemDataRole.BackgroundRole:

            health = project.health_color

            if health == ProjectHealth.RED:
                return QBrush(QColor("#FCE8E6"))

            if health == ProjectHealth.YELLOW:
                return QBrush(QColor("#FFF3D6"))

        if role == Qt.ItemDataRole.UserRole:
            return project.id

        return None


class ProjectDialog(QDialog):
    """Диалог создания/редактирования проекта."""

    def __init__(self, parent=None, project: Project = None):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle("Новый проект" if not project else "Редактирование проекта")
        self.setMinimumWidth(500)
        self._init_ui()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.edt_code = QLineEdit()
        self.edt_code.setPlaceholderText("Шифр проекта")

        self.edt_name = QLineEdit()
        self.edt_name.setPlaceholderText("Название проекта")

        self.edt_customer = QLineEdit()
        self.edt_customer.setPlaceholderText('Заказчик')

        self.edt_end_customer = QLineEdit()
        self.edt_end_customer.setPlaceholderText("Конечный заказчик")

        self.edt_gip = QLineEdit()
        self.edt_gip.setPlaceholderText("Руководитель проекта")

        self.spn_contract = QLineEdit()
        self.spn_contract.setPlaceholderText("Введите сумму Договора")

        self.cmb_status = QComboBox()
        self.cmb_status.addItems([s.value for s in ProjectStatus])

        self.cmb_project_type = QComboBox()

        for project_type in ProjectType:
            self.cmb_project_type.addItem(
                project_type.value,
                project_type.value
            )

        self.dt_start = NullableDateEdit()
        self.dt_end = NullableDateEdit()

        self.edt_description = QTextEdit()
        self.edt_description.setMaximumHeight(80)

        layout.addRow("Шифр:", self.edt_code)
        layout.addRow("Название:", self.edt_name)
        layout.addRow("Тип проекта:",self.cmb_project_type)
        layout.addRow("Контрагент:", self.edt_customer)
        layout.addRow("Конечный заказчик:", self.edt_end_customer)
        layout.addRow("ГИП:", self.edt_gip)
        layout.addRow("Договорная сумма (₽):", self.spn_contract)
        layout.addRow("Статус:", self.cmb_status)
        layout.addRow("Дата начала:", self.dt_start)
        layout.addRow("Дата окончания:", self.dt_end)
        layout.addRow("Описание:", self.edt_description)

        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Сохранить")
        self.btn_cancel = QPushButton("Отмена")
        self.btn_save.clicked.connect(
            self._save_dialog
        )
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_cancel)
        layout.addRow(btn_layout)

        if self.project:
            self.edt_code.setText(self.project.code or "")
            self.edt_name.setText(self.project.name)
            self.edt_customer.setText(self.project.customer or "")
            self.edt_end_customer.setText(self.project.end_customer or "")
            self.edt_gip.setText(self.project.gip or "")
            self.spn_contract.setText(str(self.project.contract_sum or 0))
            idx = self.cmb_status.findText(self.project.status.value)
            if idx >= 0:
                self.cmb_status.setCurrentIndex(idx)
            if self.project.start_date:
                self.dt_start.setDate(
                    QDate(
                        self.project.start_date.year,
                        self.project.start_date.month,
                        self.project.start_date.day
                    )
                )
            if self.project.end_date:
                self.dt_end.setDate(
                    QDate(
                        self.project.end_date.year,
                        self.project.end_date.month,
                        self.project.end_date.day
                    )
                )
            if self.project.project_type:
                idx = self.cmb_project_type.findData(
                    self.project.project_type
                )

                if idx >= 0:
                    self.cmb_project_type.setCurrentIndex(idx)

            desc = self.project.description
            self.edt_description.setPlainText(str(desc) if desc is not None else "")

    def _save_dialog(self):
        if self.validate_data():
            self.accept()

    def validate_data(self):
        """Проверяет данные перед сохранением."""

        if not self.edt_name.text().strip():
            QMessageBox.warning(
                self,
                "Не заполнено",
                "Укажите наименование проекта."
            )
            self.edt_name.setFocus()
            return False

        start = self.dt_start.value()
        end = self.dt_end.value()

        if start and end and end < start:
            QMessageBox.warning(
                self,
                "Ошибка дат",
                "Дата окончания не может быть раньше даты начала."
            )
            return False

        return True


class RegistryView(QWidget):
    """Окно реестра проектов."""

    def __init__(self):
        super().__init__()
        self.db: Session = SessionLocal()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        # Заголовок
        layout.addWidget(QLabel("<h2>📁 Реестр проектов</h2>"))

        # Панель фильтров
        filter_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Поиск по названию / шифру...")
        self.search_input.textChanged.connect(self._apply_filter)
        self.search_input.setStyleSheet("padding: 8px;")
        self.search_input.setMinimumWidth(300)

        self.cmb_status_filter = QComboBox()
        self.cmb_status_filter.addItem("Все статусы", None)
        for s in ProjectStatus:
            self.cmb_status_filter.addItem(s.value, s)
        self.cmb_status_filter.currentIndexChanged.connect(self._apply_filter)

        self.cmb_health_filter = QComboBox()
        self.cmb_health_filter.addItem("Все здоровья", None)
        self.cmb_health_filter.addItem("🟢 Зелёный", ProjectHealth.GREEN)
        self.cmb_health_filter.addItem("🟡 Жёлтый", ProjectHealth.YELLOW)
        self.cmb_health_filter.addItem("🔴 Красный", ProjectHealth.RED)
        self.cmb_health_filter.currentIndexChanged.connect(self._apply_filter)

        self.btn_clear_filters = QPushButton("Сбросить")
        self.btn_clear_filters.setToolTip(
            "Очистить поиск и вернуть все проекты"
        )
        self.btn_clear_filters.clicked.connect(
            self._clear_filters
        )

        filter_layout.addWidget(self.search_input)
        filter_layout.addWidget(self.cmb_status_filter)
        filter_layout.addWidget(self.cmb_health_filter)
        filter_layout.addWidget(self.btn_clear_filters)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Панель кнопок
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Новый проект")
        self.btn_edit = QPushButton("✏ Редактировать")
        self.btn_delete = QPushButton("🗑 Удалить")
        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_export = QPushButton("📥 Экспорт в Excel")

        for btn in (self.btn_add, self.btn_edit, self.btn_delete, self.btn_refresh):
            btn.setStyleSheet("padding: 8px 16px;")

        self.btn_add.clicked.connect(self._add_project)
        self.btn_edit.clicked.connect(self._edit_project)
        self.btn_delete.clicked.connect(self._delete_project)
        self.btn_refresh.clicked.connect(self._reload)
        self.btn_export.clicked.connect(self._export_registry)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_export)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Таблица
        self.model = ProjectsTableModel(self.db)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setStyleSheet("font-size: 12px;")

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        self.table.resizeColumnsToContents()  # Автоподбор при загрузке
        self.table.setWordWrap(True)  # Перенос текста

        self.table.setColumnWidth(0, 110)
        self.table.setColumnWidth(1, 260)
        self.table.setColumnWidth(2, 180)
        self.table.setColumnWidth(3, 150)
        self.table.setColumnWidth(4, 140)
        self.table.setColumnWidth(5, 100)
        self.table.setColumnWidth(6, 110)
        self.table.setColumnWidth(7, 110)
        self.table.setColumnWidth(8, 150)
        self.table.setColumnWidth(9, 150)

        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setWordWrap(False)

        self.table.doubleClicked.connect(self._open_project)

        layout.addWidget(self.table)

        # Статистика внизу
        self.lbl_stats = QLabel()
        self.lbl_stats.setStyleSheet("font-size: 12px; color: #555; padding: 5px;")
        layout.addWidget(self.lbl_stats)
        self._update_stats()

    def _apply_filter(self, *_):
        """Применяет выбранные фильтры реестра."""

        self.model.set_filters(
            search_text=self.search_input.text(),
            status=self.cmb_status_filter.currentData(),
            health=self.cmb_health_filter.currentData()
        )

        self._update_stats()

    def _reload(self):
        self.model.reload()
        self._update_stats()

    def _update_stats(self):
        """Обновляет статистику по отображаемым проектам."""

        visible = len(self.model.data_list)
        total = len(self.model.all_projects)

        green = sum(
            1
                for p in self.model.data_list
                if p.health_color == ProjectHealth.GREEN
        )

        yellow = sum(
            1
                for p in self.model.data_list
                if p.health_color == ProjectHealth.YELLOW
        )

        red = sum(
            1
                for p in self.model.data_list
                if p.health_color == ProjectHealth.RED
        )

        self.lbl_stats.setText(
            f"Показано: <b>{visible}</b> из <b>{total}</b> | "
            f"🟢 {green} | "
            f"🟡 {yellow} | "
            f"🔴 {red}"
        )

    def _add_project(self):
        dlg = ProjectDialog(self)
        if dlg.exec():
            try:
                p = Project(
                    code=dlg.edt_code.text().strip(),
                    name=dlg.edt_name.text().strip(),
                    project_type=dlg.cmb_project_type.currentData(),
                    customer=dlg.edt_customer.text().strip(),
                    end_customer=dlg.edt_end_customer.text().strip(),
                    gip=dlg.edt_gip.text().strip(),
                    contract_sum=float(
                        dlg.spn_contract.text()
                    ) if dlg.spn_contract.text() else 0,
                    status=ProjectStatus(dlg.cmb_status.currentText()),
                    start_date=dlg.dt_start.value(),
                    end_date=dlg.dt_end.value(),
                    description=dlg.edt_description.toPlainText()
                )
                self.db.add(p)
                try:
                    self.db.commit()
                except IntegrityError as e:
                    self.db.rollback()
                    QMessageBox.warning(
                        self, "Ошибка",
                        f"Проект с таким шифром уже существует.\n\n{e}"
                    )
                    return
                except Exception as e:
                    self.db.rollback()
                    QMessageBox.critical(
                        self,
                        "Ошибка",
                        f"Не удалось сохранить проект:\n{e}"
                    )
                    return
                self._reload()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))
                self.db.rollback()

    def _edit_project(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "Внимание", "Выберите проект")
            return
        project = self.model.data_list[rows[0].row()]
        dlg = ProjectDialog(self, project)
        if dlg.exec():
            project.code = dlg.edt_code.text().strip()
            project.name = dlg.edt_name.text().strip()
            project.project_type = (dlg.cmb_project_type.currentData())
            project.customer = dlg.edt_customer.text().strip()
            project.end_customer = dlg.edt_end_customer.text().strip()
            project.gip = dlg.edt_gip.text().strip()
            project.contract_sum = (
                float(dlg.spn_contract.text()) if dlg.spn_contract.text() else 0
            )
            project.status = ProjectStatus(dlg.cmb_status.currentText())
            project.start_date = dlg.dt_start.value()
            project.end_date = dlg.dt_end.value()
            project.description = dlg.edt_description.toPlainText()
            self.db.commit()
            self._reload()

    def _delete_project(self):  # Переименовать или добавить новую кнопку
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "Внимание", "Выберите проект для удаления")
            return

        project = self.model.data_list[rows[0].row()]
        reply = QMessageBox.warning(
            self, "⚠️ Полное удаление",
            f"Вы действительно хотите БЕЗВОЗВРАТНО удалить проект '{project.name}'?\n\n"
            f"Это также удалит все связанные этапы, платежи, задачи и спецификации.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete(project)
                self.db.commit()
                self._reload()
            except Exception as e:
                self.db.rollback()
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить: {e}")

    def _open_project(self, index):
        """Двойной клик — открывает детализацию проекта."""
        project = self.model.data_list[index.row()]
        detail_window = ProjectDetailView(project.id, self.db)
        detail_window.exec()
        self._reload()  # Обновляем реестр после закрытия окна

    def _export_registry(self):
        """Экспорт реестра проектов в Excel."""
        from utils.excel_exporter import export_registry

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить реестр", "Реестр_проектов.xlsx", "Excel (*.xlsx)"
        )
        if file_path:
            try:
                # Передаем список объектов Project, экспортер сам извлечет нужные поля
                export_registry(self.model.data_list, file_path)
                QMessageBox.information(
                    self,
                    "Экспорт",
                    f"Реестр успешно сохранён:\n{file_path}"
                               )
            except Exception as e:
                QMessageBox.critical(self, "Ошибка экспорта", str(e))

    def _clear_filters(self):
        """Сбрасывает все фильтры реестра."""

        self.search_input.blockSignals(True)
        self.cmb_status_filter.blockSignals(True)
        self.cmb_health_filter.blockSignals(True)

        self.search_input.clear()
        self.cmb_status_filter.setCurrentIndex(0)
        self.cmb_health_filter.setCurrentIndex(0)

        self.search_input.blockSignals(False)
        self.cmb_status_filter.blockSignals(False)
        self.cmb_health_filter.blockSignals(False)

        self._apply_filter()

    def keyPressEvent(self, event):
        """Обработка нажатий клавиш для быстрого управления."""
        if event.key() == Qt.Key.Key_Delete:
            # Если таблица в фокусе и есть выделение
            if self.table.hasFocus() and self.table.selectionModel().hasSelection():
                self._delete_project()  # Вызываем метод удаления
                event.accept()
                return

        if event.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return):
            # Двойной клик аналог - открытие проекта
            if self.table.hasFocus() and self.table.selectionModel().hasSelection():
                rows = self.table.selectionModel().selectedRows()
                if rows:
                    self._open_project(rows[0])
                    event.accept()
                    return

        super().keyPressEvent(event)

