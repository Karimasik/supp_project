# views/catalog_view.py
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout,
    QTreeView, QTableView, QSplitter,
    QPushButton, QLineEdit, QLabel,
    QFormLayout, QGroupBox, QMessageBox,
    QHeaderView, QComboBox, QAbstractItemView, QInputDialog
)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PyQt6.QtGui import QStandardItemModel, QStandardItem
from sqlalchemy.orm import Session

from models import EquipmentCatalog
from database import SessionLocal


class CatalogView(QWidget):
    """Окно каталога оборудования с деревом и карточкой."""

    def __init__(self):
        super().__init__()
        self.db: Session = SessionLocal()
        self._init_ui()
        self._load_tree()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ===== ЛЕВАЯ ПАНЕЛЬ: ДЕРЕВО + ПОИСК =====
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Поиск
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Поиск по названию...")
        self.search_input.textChanged.connect(self._filter_tree)
        self.search_input.setStyleSheet("padding: 8px; font-size: 12px;")

        # Кнопки управления
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить узел")
        self.btn_add_child = QPushButton("↳ Добавить деталь")
        self.btn_delete = QPushButton("🗑 Удалить")
        self.btn_add.clicked.connect(self._add_root_item)
        self.btn_add_child.clicked.connect(self._add_child_item)
        self.btn_delete.clicked.connect(self._delete_item)

        for btn in (self.btn_add, self.btn_add_child, self.btn_delete):
            btn.setStyleSheet("padding: 6px 12px;")
            btn_layout.addWidget(btn)

        # Дерево
        self.tree_model = QStandardItemModel()
        self.tree_model.setHorizontalHeaderLabels(["Наименование", "Категория"])

        self.tree_view = QTreeView()
        self.tree_view.setModel(self.tree_model)
        self.tree_view.setHeaderHidden(False)
        self.tree_view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree_view.selectionModel().selectionChanged.connect(self._on_tree_select)
        self.tree_view.setStyleSheet("font-size: 12px;")
        self.tree_view.expandAll()

        left_layout.addWidget(QLabel("<b>Структура оборудования</b>"))
        left_layout.addWidget(self.search_input)
        left_layout.addWidget(self.tree_view)
        left_layout.addLayout(btn_layout)

        # ===== ПРАВАЯ ПАНЕЛЬ: КАРТОЧКА =====
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # Группа «Основное»
        main_group = QGroupBox("Основные данные")
        main_form = QFormLayout()
        self.lbl_name = QLabel("—")
        self.lbl_name.setWordWrap(True)
        self.lbl_name.setStyleSheet("font-weight: bold; font-size: 13px;")
        self.lbl_category = QLabel("—")
        self.lbl_unit = QLabel("шт")
        self.edt_price = QLineEdit()
        self.edt_price.setPlaceholderText("Цена за единицу, ₽")
        self.edt_supplier = QLineEdit()
        self.edt_supplier.setPlaceholderText("Поставщик")

        main_form.addRow("Название:", self.lbl_name)
        main_form.addRow("Категория:", self.lbl_category)
        main_form.addRow("Ед. изм.:", self.lbl_unit)
        main_form.addRow("Цена (₽):", self.edt_price)
        main_form.addRow("Поставщик:", self.edt_supplier)
        main_group.setLayout(main_form)

        # Группа «Калькуляция» (из твоего Excel)
        calc_group = QGroupBox("Данные калькуляции (из Сочинская ТЭС)")
        calc_form = QFormLayout()
        self.edt_weight = QLineEdit()
        self.edt_weight.setPlaceholderText("Вес заготовки, кг")
        self.edt_material_cost = QLineEdit()
        self.edt_material_cost.setPlaceholderText("Стоимость материала, ₽")
        self.edt_labor_hours = QLineEdit()
        self.edt_labor_hours.setPlaceholderText("Нормочасы, чел·ч")
        self.edt_subcontract = QLineEdit()
        self.edt_subcontract.setPlaceholderText("Субподряд, ₽")
        self.edt_purchased = QLineEdit()
        self.edt_purchased.setPlaceholderText("Покупные изделия, ₽")

        calc_form.addRow("Вес заготовки (кг):", self.edt_weight)
        calc_form.addRow("Материал (₽):", self.edt_material_cost)
        calc_form.addRow("Нормочасы (чел·ч):", self.edt_labor_hours)
        calc_form.addRow("Субподряд (₽):", self.edt_subcontract)
        calc_form.addRow("Покупные (₽):", self.edt_purchased)
        calc_group.setLayout(calc_form)

        # Описание
        desc_group = QGroupBox("Описание / Примечание")
        desc_layout = QVBoxLayout()
        from PyQt6.QtWidgets import QTextEdit
        self.edt_description = QTextEdit()
        self.edt_description.setMaximumHeight(100)
        desc_layout.addWidget(self.edt_description)
        desc_group.setLayout(desc_layout)

        # Кнопка сохранения
        self.btn_save = QPushButton("💾 Сохранить изменения")
        self.btn_save.setStyleSheet(
            """
            QPushButton {
                background-color: #27ae60; color: white;
                padding: 10px; font-size: 13px; font-weight: bold;
            }
            QPushButton:hover { background-color: #229954; }
        """
        )
        self.btn_save.clicked.connect(self._save_current)

        right_layout.addWidget(main_group)
        right_layout.addWidget(calc_group)
        right_layout.addWidget(desc_group)
        right_layout.addWidget(self.btn_save)
        right_layout.addStretch()

        # Собираем splitter
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([400, 600])

        layout.addWidget(splitter)

        self.current_item_id = None  # ID выбранной записи

    # ===== ЗАГРУЗКА ДЕРЕВА =====
    def _load_tree(self, filter_text: str = ""):
        """Загружает каталог из БД в дерево."""
        self.tree_model.removeRows(0, self.tree_model.rowCount())

        query = self.db.query(EquipmentCatalog)
        if filter_text:
            query = query.filter(EquipmentCatalog.name.ilike(f"%{filter_text}%"))

        items = query.all()

        # Словарь id -> QStandardItem для быстрого поиска родителя
        item_map = {}
        for eq in items:
            item_map[eq.id] = QStandardItem(eq.name)
            item_map[eq.id].setData(eq.id, Qt.ItemDataRole.UserRole)
            item_map[eq.id].setEditable(False)

            cat_item = QStandardItem(eq.category or "—")
            cat_item.setEditable(False)
            item_map[eq.id].appendRow([item_map[eq.id].clone(), cat_item])

        # Второй проход: привязываем к родителям
        root_items = []
        for eq in items:
            node = item_map[eq.id]
            if eq.parent_id and eq.parent_id in item_map:
                # Уже добавили как копию — нужно перестроить
                pass
            else:
                root_items.append(node)

        # Перестраиваем дерево правильно (через рекурсию)
        self.tree_model.removeRows(0, self.tree_model.rowCount())
        self._build_tree_recursive(None, self.tree_model.invisibleRootItem(), items)
        self.tree_view.expandAll()

    def _build_tree_recursive(self, parent_id, parent_qt_item, all_items):
        """Рекурсивно строит дерево."""
        children = [eq for eq in all_items if eq.parent_id == parent_id]
        for eq in children:
            name_item = QStandardItem(eq.name)
            name_item.setData(eq.id, Qt.ItemDataRole.UserRole)
            name_item.setEditable(False)
            cat_item = QStandardItem(eq.category or "—")
            cat_item.setEditable(False)
            parent_qt_item.appendRow([name_item, cat_item])
            self._build_tree_recursive(eq.id, name_item, all_items)

    # ===== ОБРАБОТЧИКИ =====
    def _on_tree_select(self, selected, deselected):
        """При клике на узел — загружаем данные в карточку."""
        indexes = selected.indexes()
        if not indexes:
            return
        item = self.tree_model.itemFromIndex(indexes[0])
        item_id = item.data(Qt.ItemDataRole.UserRole)
        if not item_id:
            return

        eq = self.db.get(EquipmentCatalog, item_id)
        if not eq:
            return

        self.current_item_id = eq.id
        self.lbl_name.setText(eq.name)
        self.lbl_category.setText(eq.category or "—")
        self.lbl_unit.setText(eq.unit or "шт")
        self.edt_price.setText(str(eq.price) if eq.price else "")
        self.edt_supplier.setText(eq.supplier or "")
        self.edt_weight.setText(str(eq.weight_kg) if eq.weight_kg else "")
        self.edt_material_cost.setText(
            str(eq.material_cost_per_kg) if eq.material_cost_per_kg else ""
        )
        self.edt_labor_hours.setText(str(eq.labor_hours) if eq.labor_hours else "")
        self.edt_subcontract.setText(
            str(eq.subcontract_cost) if eq.subcontract_cost else ""
        )
        self.edt_purchased.setText(str(eq.purchased_cost) if eq.purchased_cost else "")
        self.edt_description.setPlainText(str(eq.description) if eq.description else "")

    def _save_current(self):
        """Сохраняет изменения текущей записи."""
        if not self.current_item_id:
            QMessageBox.warning(self, "Внимание", "Выберите позицию в дереве")
            return

        eq = self.db.get(EquipmentCatalog, self.current_item_id)
        try:
            eq.price = float(self.edt_price.text()) if self.edt_price.text() else 0
            eq.supplier = self.edt_supplier.text()
            eq.weight_kg = (
                float(self.edt_weight.text()) if self.edt_weight.text() else 0
            )
            eq.material_cost_per_kg = (
                float(
                    self.edt_material_cost.text()
                ) if self.edt_material_cost.text() else 0
            )
            eq.labor_hours = (
                float(self.edt_labor_hours.text()) if self.edt_labor_hours.text() else 0
            )
            eq.subcontract_cost = (
                float(self.edt_subcontract.text()) if self.edt_subcontract.text() else 0
            )
            eq.purchased_cost = (
                float(self.edt_purchased.text()) if self.edt_purchased.text() else 0
            )
            eq.description = self.edt_description.toPlainText()
            self.db.commit()
            QMessageBox.information(self, "Успех", "Изменения сохранены")
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Неверный формат числа: {e}")
            self.db.rollback()

    def _add_root_item(self):
        """Добавить корневой узел (например, КОРПУС, РОТОР)."""
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "Новый узел", "Название:")
        if ok and name:
            new_item = EquipmentCatalog(name=name, category="Узел")
            self.db.add(new_item)
            self.db.commit()
            self._load_tree()

    def _add_child_item(self):
        indexes = self.tree_view.selectedIndexes()
        if not indexes:
            QMessageBox.warning(
                self,
                "Внимание",
                "Сначала выберите родительский узел в дереве"
            )
            return

        # Берем первую колонку (имя)
        item = self.tree_model.itemFromIndex(indexes[0])
        parent_id = item.data(Qt.ItemDataRole.UserRole)
        parent_name = item.text()

        name, ok = QInputDialog.getText(
            self, "Новый вложенный элемент",
            f"Название элемента (будет добавлен в: '{parent_name}'):"
        )
        if ok and name.strip():
            new_item = EquipmentCatalog(
                name=name.strip(),
                parent_id=parent_id,
                category="Подузел/Деталь"
            )
            self.db.add(new_item)
            self.db.commit()
            self._load_tree()
            # Разворачиваем родителя, чтобы увидеть новый элемент
            # (можно добавить логику поиска и разворачивания конкретного узла)

    def _delete_item(self):
        """Удалить выбранную позицию (с дочерними)."""
        indexes = self.tree_view.selectedIndexes()
        if not indexes:
            return

        item = self.tree_model.itemFromIndex(indexes[0])
        item_id = item.data(Qt.ItemDataRole.UserRole)  # ← сначала получаем ID
        if not item_id:
            return

        eq = self.db.get(EquipmentCatalog, item_id)
        if not eq:
            return

        # Проверка: используется ли позиция в спецификациях проектов
        from models import ProjectEquipment
        used = self.db.query(ProjectEquipment).filter(
            ProjectEquipment.catalog_item_id == item_id
        ).count()
        if used > 0:
            QMessageBox.warning(
                self, "Нельзя удалить",
                f"Позиция '{eq.name}' используется в {used} спецификациях проектов.\n"
                "Сначала удалите её из спецификаций."
            )
            return

        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить '{item.text()}' и все вложенные позиции?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete(eq)
            self.db.commit()
            self._load_tree()

    def _filter_tree(self, text):
        self._load_tree(filter_text=text)