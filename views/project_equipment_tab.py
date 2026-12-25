# views/project_equipment_tab.py
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QSplitter,
    QTreeView, QTableView, QPushButton, QLineEdit,
    QLabel, QHeaderView, QMessageBox, QSpinBox,
    QDoubleSpinBox, QAbstractItemView, QTreeWidget, QTreeWidgetItem
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PyQt6.QtGui import QStandardItemModel, QStandardItem
from sqlalchemy.orm import Session

from models import Project, EquipmentCatalog, ProjectEquipment
from database import SessionLocal


class ProjectEquipmentModel(QAbstractTableModel):
    """Модель спецификации проекта."""
    HEADERS = [
        "Наименование",
        "Категория",
        "Кол-во",
        "Цена (₽)",
        "Сумма (₽)",
        "Примечание"
    ]

    def __init__(self, project: Project):
        super().__init__()
        self.project = project
        self.items = project.equipment

    def reload(self):
        self.beginResetModel()
        self.items = self.project.equipment
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self.items)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        item = self.items[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return item.catalog_item.name if item.catalog_item else "—"
            if col == 1:
                return item.catalog_item.category if item.catalog_item else "—"
            if col == 2:
                return f"{item.quantity:.2f}"
            if col == 3:
                return f"{item.catalog_item.price:,.0f}".replace(
                    ",",
                    " "
                ) if item.catalog_item else "—"
            if col == 4:
                return f"{item.total_price:,.0f}".replace(",", " ")
            if col == 5:
                return item.note or "—"
        return None


class ProjectEquipmentTab(QWidget):
    """Вкладка «Оборудование проекта»."""

    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self._init_ui()
        self._load_catalog_tree()

    def _init_ui(self):
        layout = QHBoxLayout(self)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ===== ЛЕВАЯ ПАНЕЛЬ: КАТАЛОГ =====
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        left_layout.addWidget(QLabel("<b>📚 Каталог оборудования</b>"))

        self.search_catalog = QLineEdit()
        self.search_catalog.setPlaceholderText("🔍 Поиск в каталоге...")
        self.search_catalog.textChanged.connect(self._load_catalog_tree)
        self.search_catalog.setStyleSheet("padding: 6px;")
        left_layout.addWidget(self.search_catalog)

        self.catalog_tree = QTreeView()
        self.catalog_model = QStandardItemModel()
        self.catalog_model.setHorizontalHeaderLabels(["Наименование", "Цена (₽)"])
        self.catalog_tree.setModel(self.catalog_model)
        self.catalog_tree.setHeaderHidden(False)
        self.catalog_tree.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        left_layout.addWidget(self.catalog_tree)

        # ===== ПРАВАЯ ПАНЕЛЬ: СПЕЦИФИКАЦИЯ ПРОЕКТА =====
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        right_layout.addWidget(QLabel("<b>📋 Спецификация проекта</b>"))

        # Кнопка добавления
        btn_add_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить из каталога")
        self.btn_add.setStyleSheet(
            """
            QPushButton {
                background-color: #27ae60; color: white;
                padding: 8px 16px; font-weight: bold;
            }
            QPushButton:hover { background-color: #229954; }
        """
        )
        self.btn_add.clicked.connect(self._add_to_project)
        btn_add_layout.addWidget(self.btn_add)
        btn_add_layout.addStretch()

        self.btn_remove = QPushButton("🗑 Удалить")
        self.btn_remove.clicked.connect(self._remove_from_project)
        btn_add_layout.addWidget(self.btn_remove)

        right_layout.addLayout(btn_add_layout)

        # Таблица спецификации
        self.spec_model = ProjectEquipmentModel(self.project)
        self.spec_table = QTableView()
        self.spec_table.setModel(self.spec_model)
        self.spec_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.spec_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        right_layout.addWidget(self.spec_table)

        self.spec_tree = QTreeWidget()

        self.spec_tree.setHeaderLabels([
            "Позиция",
            "Наименование",
            "Количество",
            "Стоимость, ₽"
        ])

        self.spec_tree.setAlternatingRowColors(True)
        self.spec_tree.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        right_layout.addWidget(self.spec_tree)

        # Итоговая строка
        self.lbl_total = QLabel()
        self.lbl_total.setStyleSheet(
            """
            font-size: 16px; font-weight: bold; padding: 15px;
            background-color: #ecf0f1; border-radius: 5px;
        """
        )
        self._update_total()
        right_layout.addWidget(self.lbl_total)

        # Собираем splitter
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([400, 700])

        layout.addWidget(splitter)

    def _load_catalog_tree(self, filter_text=""):
        """Загружает каталог в дерево."""
        self.catalog_model.removeRows(0, self.catalog_model.rowCount())

        query = self.db.query(EquipmentCatalog)
        if filter_text:
            query = query.filter(EquipmentCatalog.name.ilike(f"%{filter_text}%"))

        items = query.all()

        # Строим дерево рекурсивно
        self._build_tree(None, self.catalog_model.invisibleRootItem(), items)
        self.catalog_tree.expandAll()

    def _build_tree(self, parent_id, parent_qt_item, all_items):
        children = [eq for eq in all_items if eq.parent_id == parent_id]
        for eq in children:
            name_item = QStandardItem(eq.name)
            name_item.setData(eq.id, Qt.ItemDataRole.UserRole)
            name_item.setEditable(False)

            price_item = QStandardItem(
                f"{eq.price:,.0f}".replace(",", " ") if eq.price else "—"
            )
            price_item.setEditable(False)

            parent_qt_item.appendRow([name_item, price_item])
            self._build_tree(eq.id, name_item, all_items)

    def _add_to_project(self):
        """Добавляет выбранную позицию из каталога в спецификацию."""
        indexes = self.catalog_tree.selectedIndexes()
        if not indexes:
            QMessageBox.warning(self, "Внимание", "Выберите позицию в каталоге")
            return

        item = self.catalog_model.itemFromIndex(indexes[0])
        catalog_id = item.data(Qt.ItemDataRole.UserRole)
        if not catalog_id:
            return

        # Проверяем, нет ли уже в спецификации
        existing = next(
            (e for e in self.project.equipment if e.catalog_item_id == catalog_id),
            None
        )
        if existing:
            QMessageBox.information(
                self,
                "Внимание",
                "Эта позиция уже есть в спецификации"
            )
            return

        # Добавляем
        new_item = ProjectEquipment(
            project_id=self.project.id,
            catalog_item_id=catalog_id,
            quantity=1.0
        )
        self.db.add(new_item)
        self.db.commit()

        self.spec_model.reload()
        self._update_total()

    def _remove_from_project(self):
        """Удаляет выбранную позицию из спецификации."""
        rows = self.spec_table.selectionModel().selectedRows()
        if not rows:
            return

        item = self.spec_model.items[rows[0].row()]
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить '{item.catalog_item.name}' из спецификации?"
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete(item)
            self.db.commit()
            self.spec_model.reload()
            self._update_total()

    def _update_total(self):
        """Обновляет итоговую сумму."""
        total = sum(item.total_price for item in self.project.equipment)
        self.lbl_total.setText(
            f"💰 Стоимость основного оборудования: {total:,.0f} ₽".replace(",", " ")
        )

    def _reload_spec_tree(self):
        """Строит дерево проектной спецификации."""
        self.spec_tree.clear()
        items = (
            self.db.query(ProjectEquipment)
            .filter(
                ProjectEquipment.project_id
                == self.project.id
            )
            .order_by(ProjectEquipment.id)
            .all()
        )
        by_parent = {}
        for item in items:
            by_parent.setdefault(
                item.parent_id,
                []
            ).append(item)

        def add_children(parent_id, parent_widget):
            for item in by_parent.get(parent_id, []):
                tree_item = QTreeWidgetItem([
                    item.position_code or "—",
                    item.display_name,
                    f"{item.quantity or 0:g}",
                    f"{item.total_price:,.2f}".replace(",", " ")
                ])
                tree_item.setData(
                    0,
                    Qt.ItemDataRole.UserRole,
                    item.id
                )
                if parent_widget is None:
                    self.spec_tree.addTopLevelItem(
                        tree_item
                    )
                else:
                    parent_widget.addChild(
                        tree_item
                    )
                add_children(item.id, tree_item)

        add_children(None, None)
        self.spec_tree.expandAll()