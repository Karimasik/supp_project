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

from models import Project, ProjectStatus, ProjectHealth
from database import SessionLocal
from views.project_detail_view import ProjectDetailView


class ProjectsTableModel(QAbstractTableModel):
    """Модель таблицы проектов."""

    HEADERS = [
        "Шифр", "Название", "Заказчик", "ГИП", "Статус",
        "Здоровье", "Начало", "Окончание", "Договор (₽)",
        "Остаток (₽)"
    ]

    def __init__(self, db: Session):
        super().__init__()
        self.db = db
        self.data_list = []
        self.reload()

    def reload(self):
        self.beginResetModel()
        self.data_list = (
            self.db.query(Project).order_by(Project.start_date.desc()).all()
        )
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self.data_list)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row = self.data_list[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return row.code or "—"
            if col == 1:
                return row.name
            if col == 2:
                return row.customer or "—"
            if col == 3:
                return row.gip or "—"
            if col == 4:
                return row.status.value if row.status else "—"
            if col == 5:
                return row.health_color.value if row.health_color else "🟢"
            if col == 6:
                return row.start_date.strftime("%d.%m.%Y") if row.start_date else "—"
            if col == 7:
                return row.end_date.strftime("%d.%m.%Y") if row.end_date else "—"
            if col == 8:
                return f"{row.contract_sum:,.0f}".replace(
                    ",",
                    " "
                ) if row.contract_sum else "—"
            if col == 9:
                return f"{row.total_remaining:,.0f}".replace(",", " ")

        # Цветовая подсветка строки по здоровью проекта
        if role == Qt.ItemDataRole.BackgroundRole:
            health = row.health_color
            if health == ProjectHealth.RED:
                return QBrush(QColor(255, 200, 200))  # Светло-красный
            elif health == ProjectHealth.YELLOW:
                return QBrush(QColor(255, 245, 200))  # Светло-жёлтый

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
        self.edt_gip = QLineEdit()
        self.edt_gip.setPlaceholderText("Руководитель проекта")

        self.spn_contract = QLineEdit()
        self.spn_contract.setPlaceholderText("Введите сумму Договора")

        self.cmb_status = QComboBox()
        self.cmb_status.addItems([s.value for s in ProjectStatus])

        self.dt_start = QDateEdit()
        self.dt_start.setCalendarPopup(True)
        self.dt_start.setDate(QDate.currentDate())

        self.dt_end = QDateEdit()
        self.dt_end.setCalendarPopup(True)
        self.dt_end.setDate(QDate.currentDate().addMonths(12))

        self.edt_description = QTextEdit()
        self.edt_description.setMaximumHeight(80)

        layout.addRow("Шифр:", self.edt_code)
        layout.addRow("Название:", self.edt_name)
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
        self.btn_save.clicked.connect(self.accept)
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
            self.edt_description.setPlainText(self.project.description or "")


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

        filter_layout.addWidget(self.search_input)
        filter_layout.addWidget(self.cmb_status_filter)
        filter_layout.addWidget(self.cmb_health_filter)
        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Панель кнопок
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Новый проект")
        self.btn_edit = QPushButton("✏ Редактировать")
        self.btn_delete = QPushButton("🗑 Архивировать")
        self.btn_refresh = QPushButton("🔄 Обновить")
        self.btn_export = QPushButton("📥 Экспорт в Excel")

        for btn in (self.btn_add, self.btn_edit, self.btn_delete, self.btn_refresh):
            btn.setStyleSheet("padding: 8px 16px;")

        self.btn_add.clicked.connect(self._add_project)
        self.btn_edit.clicked.connect(self._edit_project)
        self.btn_delete.clicked.connect(self._archive_project)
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
        self.table.doubleClicked.connect(self._open_project)

        layout.addWidget(self.table)

        # Статистика внизу
        self.lbl_stats = QLabel()
        self.lbl_stats.setStyleSheet("font-size: 12px; color: #555; padding: 5px;")
        layout.addWidget(self.lbl_stats)
        self._update_stats()

    def _apply_filter(self):
        """Применяет фильтры (упрощённая версия — фильтруем по отображаемым данным)."""
        # Для простоты — просто перезагружаем (в продакшене — через QSortFilterProxyModel)
        self._reload()

    def _reload(self):
        self.model.reload()
        self._update_stats()

    def _update_stats(self):
        total = len(self.model.data_list)
        green = sum(
            1 for p in self.model.data_list if p.health_color == ProjectHealth.GREEN
        )
        yellow = sum(
            1 for p in self.model.data_list if p.health_color == ProjectHealth.YELLOW
        )
        red = sum(
            1 for p in self.model.data_list if p.health_color == ProjectHealth.RED
        )
        self.lbl_stats.setText(
            f"Всего проектов: <b>{total}</b> | "
            f"🟢 {green} | 🟡 {yellow} | 🔴 {red}"
        )

    def _add_project(self):
        dlg = ProjectDialog(self)
        if dlg.exec():
            try:
                p = Project(
                    code=dlg.edt_code.text().strip(),
                    name=dlg.edt_name.text().strip(),
                    customer=dlg.edt_customer.text().strip(),
                    end_customer=dlg.edt_end_customer.text().strip(),
                    gip=dlg.edt_gip.text().strip(),
                    contract_sum=float(
                        dlg.spn_contract.text()
                    ) if dlg.spn_contract.text() else 0,
                    status=ProjectStatus(dlg.cmb_status.currentText()),
                    start_date=dlg.dt_start.date().toPyDate(),
                    end_date=dlg.dt_end.date().toPyDate(),
                    description=dlg.edt_description.toPlainText()
                )
                self.db.add(p)
                self.db.commit()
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
            project.customer = dlg.edt_customer.text().strip()
            project.end_customer = dlg.edt_end_customer.text().strip()
            project.gip = dlg.edt_gip.text().strip()
            project.contract_sum = (
                float(dlg.spn_contract.text()) if dlg.spn_contract.text() else 0
            )
            project.status = ProjectStatus(dlg.cmb_status.currentText())
            project.start_date = dlg.dt_start.date().toPyDate()
            project.end_date = dlg.dt_end.date().toPyDate()
            project.description = dlg.edt_description.toPlainText()
            self.db.commit()
            self._reload()

    def _archive_project(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        project = self.model.data_list[rows[0].row()]
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Архивировать проект '{project.name}'?"
        )
        if reply == QMessageBox.StandardButton.Yes:
            project.status = ProjectStatus.ARCHIVED
            self.db.commit()
            self._reload()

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

