# views/resources_view.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QTableView, QPushButton, QLineEdit,
    QHeaderView, QMessageBox, QDialog,
    QFormLayout, QComboBox, QDoubleSpinBox,
    QLabel
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex
from sqlalchemy.orm import Session

from models import Resource
from database import SessionLocal


class ResourcesTableModel(QAbstractTableModel):
    """Модель таблицы сотрудников."""

    HEADERS = ["ID", "ФИО", "Роль", "Часовая ставка (₽)"]

    def __init__(self, db: Session):
        super().__init__()
        self.db = db
        self.data_list = []
        self.reload()

    def reload(self):
        self.beginResetModel()
        self.data_list = self.db.query(Resource).all()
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
        if role == Qt.ItemDataRole.DisplayRole:
            col = index.column()
            if col == 0:
                return str(row.id)
            if col == 1:
                return row.full_name
            if col == 2:
                return row.role or "—"
            if col == 3:
                return f"{row.hourly_rate:,.2f}".replace(",", " ")
        return None


class EmployeeDialog(QDialog):
    """Диалог добавления/редактирования сотрудника."""

    def __init__(self, parent=None, employee: Resource = None):
        super().__init__(parent)
        self.employee = employee
        self.setWindowTitle("Сотрудник" if not employee else "Редактирование")
        self.setMinimumWidth(400)
        self._init_ui()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.edt_name = QLineEdit()
        self.edt_name.setPlaceholderText("Иванов Иван Иванович")

        self.cmb_role = QComboBox()
        self.cmb_role.addItems([
            "ГИП", "Инженер-конструктор", "Сметчик",
            "Начальник ОМТС", "Директор производства", "Другое"
        ])
        self.cmb_role.setEditable(True)

        self.spn_rate = QDoubleSpinBox()
        self.spn_rate.setRange(0, 100000)
        self.spn_rate.setDecimals(2)
        self.spn_rate.setSuffix(" ₽/час")
        self.spn_rate.setValue(1200)  # Средняя ставка из твоей калькуляции

        layout.addRow("ФИО:", self.edt_name)
        layout.addRow("Роль:", self.cmb_role)
        layout.addRow("Ставка:", self.spn_rate)

        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Сохранить")
        self.btn_cancel = QPushButton("Отмена")
        self.btn_save.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_cancel)
        layout.addRow(btn_layout)

        # Если редактируем — заполняем
        if self.employee:
            self.edt_name.setText(self.employee.full_name)
            idx = self.cmb_role.findText(self.employee.role)
            if idx >= 0:
                self.cmb_role.setCurrentIndex(idx)
            else:
                self.cmb_role.setEditText(self.employee.role)
            self.spn_rate.setValue(self.employee.hourly_rate or 0)


class ResourcesView(QWidget):
    """Окно справочника сотрудников."""

    def __init__(self):
        super().__init__()
        self.db: Session = SessionLocal()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        # Заголовок
        layout.addWidget(QLabel("<h2>👥 Справочник сотрудников</h2>"))

        # Панель кнопок
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить")
        self.btn_edit = QPushButton("✏ Редактировать")
        self.btn_delete = QPushButton("🗑 Удалить")
        self.btn_refresh = QPushButton("🔄 Обновить")

        for btn in (self.btn_add, self.btn_edit, self.btn_delete, self.btn_refresh):
            btn.setStyleSheet("padding: 8px 16px;")

        self.btn_add.clicked.connect(self._add_employee)
        self.btn_edit.clicked.connect(self._edit_employee)
        self.btn_delete.clicked.connect(self._delete_employee)
        self.btn_refresh.clicked.connect(self._reload)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Таблица
        self.model = ResourcesTableModel(self.db)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setStyleSheet("font-size: 12px;")

        layout.addWidget(self.table)

    def _reload(self):
        self.model.reload()

    def _add_employee(self):
        dlg = EmployeeDialog(self)
        if dlg.exec():
            emp = Resource(
                full_name=dlg.edt_name.text().strip(),
                role=dlg.cmb_role.currentText().strip(),
                hourly_rate=dlg.spn_rate.value()
            )
            self.db.add(emp)
            self.db.commit()
            self._reload()

    def _edit_employee(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "Внимание", "Выберите сотрудника")
            return

        emp = self.model.data_list[rows[0].row()]
        dlg = EmployeeDialog(self, emp)
        if dlg.exec():
            emp.full_name = dlg.edt_name.text().strip()
            emp.role = dlg.cmb_role.currentText().strip()
            emp.hourly_rate = dlg.spn_rate.value()
            self.db.commit()
            self._reload()

    def _delete_employee(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return

        emp = self.model.data_list[rows[0].row()]
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить сотрудника '{emp.full_name}'?"
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete(emp)
            self.db.commit()
            self._reload()