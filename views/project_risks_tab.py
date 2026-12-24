# views/project_risks_tab.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableView,
                              QPushButton, QLabel, QHeaderView, QMessageBox,
                              QDialog, QFormLayout, QLineEdit, QSpinBox,
                              QDateEdit, QTextEdit, QComboBox)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QDate
from sqlalchemy.orm import Session

from models import Project, ProjectRisk


class RisksTableModel(QAbstractTableModel):
    HEADERS = ["№", "Тип", "Риск / Действие", "Вероятность", "Влияние",
               "План управления", "Ответственный", "Срок", "Статус"]

    def __init__(self, project: Project):
        super().__init__()
        self.project = project

    @property
    def risks(self):
        return self.project.risks

    def rowCount(self, parent=QModelIndex()):
        return len(self.risks)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        risk = self.risks[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0: return str(risk.priority or index.row() + 1)
            if col == 1: return risk.risk_type or "—"
            if col == 2: return risk.description or "—"
            if col == 3: return risk.probability or "—"
            if col == 4: return risk.impact or "—"
            if col == 5: return (risk.mitigation_plan or "—")[:80] + ("..." if len(risk.mitigation_plan or "") > 80 else "")
            if col == 6: return risk.responsible or "—"
            if col == 7: return risk.deadline.strftime("%d.%m.%Y") if risk.deadline else "—"
            if col == 8: return risk.execution_status or "—"
        return None


class RiskDialog(QDialog):
    def __init__(self, parent=None, risk: ProjectRisk = None):
        super().__init__(parent)
        self.risk = risk
        self.setWindowTitle("Новый риск" if not risk else "Редактирование риска")
        self.setMinimumWidth(700)
        self._init_ui()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.spn_priority = QSpinBox()
        self.spn_priority.setRange(1, 10)

        self.cmb_type = QComboBox()
        self.cmb_type.setEditable(True)
        self.cmb_type.addItems(["Финансовый", "Производственный", "Снабжение", "Договорной", "Технический"])

        self.edt_description = QTextEdit()
        self.edt_description.setMaximumHeight(100)

        self.edt_scenario = QTextEdit()
        self.edt_scenario.setMaximumHeight(100)

        self.cmb_probability = QComboBox()
        self.cmb_probability.addItems(["Низкая", "Средняя", "Высокая"])

        self.cmb_impact = QComboBox()
        self.cmb_impact.addItems(["Низкое", "Среднее", "Высокое"])

        self.edt_mitigation = QTextEdit()
        self.edt_mitigation.setMaximumHeight(100)

        self.edt_contingency = QTextEdit()
        self.edt_contingency.setMaximumHeight(100)

        self.edt_responsible = QLineEdit()
        self.dt_deadline = QDateEdit()
        self.dt_deadline.setCalendarPopup(True)

        self.cmb_status = QComboBox()
        self.cmb_status.setEditable(True)
        self.cmb_status.addItems(["Открыт", "В работе", "Закрыт", "Реализовался"])

        layout.addRow("Приоритет:", self.spn_priority)
        layout.addRow("Тип риска:", self.cmb_type)
        layout.addRow("Описание риска:", self.edt_description)
        layout.addRow("Сценарий реализации:", self.edt_scenario)
        layout.addRow("Вероятность:", self.cmb_probability)
        layout.addRow("Влияние:", self.cmb_impact)
        layout.addRow("План управления рисками:", self.edt_mitigation)
        layout.addRow("План при реализации:", self.edt_contingency)
        layout.addRow("Ответственный:", self.edt_responsible)
        layout.addRow("Срок:", self.dt_deadline)
        layout.addRow("Статус:", self.cmb_status)

        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Сохранить")
        self.btn_cancel = QPushButton("Отмена")
        self.btn_save.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_cancel)
        layout.addRow(btn_layout)

        if self.risk:
            self.spn_priority.setValue(self.risk.priority or 1)
            idx = self.cmb_type.findText(self.risk.risk_type or "")
            if idx >= 0:
                self.cmb_type.setCurrentIndex(idx)
            else:
                self.cmb_type.setEditText(self.risk.risk_type or "")
            self.edt_description.setPlainText(self.risk.description or "")
            self.edt_scenario.setPlainText(self.risk.scenario or "")
            idx = self.cmb_probability.findText(self.risk.probability or "")
            if idx >= 0:
                self.cmb_probability.setCurrentIndex(idx)
            idx = self.cmb_impact.findText(self.risk.impact or "")
            if idx >= 0:
                self.cmb_impact.setCurrentIndex(idx)
            self.edt_mitigation.setPlainText(self.risk.mitigation_plan or "")
            self.edt_contingency.setPlainText(self.risk.contingency_plan or "")
            self.edt_responsible.setText(self.risk.responsible or "")
            if self.risk.deadline:
                self.dt_deadline.setDate(QDate(self.risk.deadline.year,
                                                self.risk.deadline.month,
                                                self.risk.deadline.day))
            idx = self.cmb_status.findText(self.risk.execution_status or "")
            if idx >= 0:
                self.cmb_status.setCurrentIndex(idx)
            else:
                self.cmb_status.setEditText(self.risk.execution_status or "")


class ProjectRisksTab(QWidget):
    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        header = QLabel("<h3>⚠️ Риски и действия</h3>")
        layout.addWidget(header)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить риск")
        self.btn_add_template = QPushButton("📋 5 типовых рисков")
        self.btn_edit = QPushButton("✏ Редактировать")
        self.btn_delete = QPushButton("🗑 Удалить")
        self.btn_refresh = QPushButton("🔄 Обновить")

        for btn in (self.btn_add, self.btn_add_template, self.btn_edit,
                    self.btn_delete, self.btn_refresh):
            btn.setStyleSheet("padding: 8px 14px;")

        self.btn_add.clicked.connect(self._add_risk)
        self.btn_add_template.clicked.connect(self._fill_from_template)
        self.btn_edit.clicked.connect(self._edit_risk)
        self.btn_delete.clicked.connect(self._delete_risk)
        self.btn_refresh.clicked.connect(self._reload)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_add_template)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.model = RisksTableModel(self.project)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("font-size: 12px;")
        self.table.doubleClicked.connect(self._edit_risk)
        layout.addWidget(self.table)

    def _reload(self):
        self.db.refresh(self.project)
        self.model.beginResetModel()
        self.model.endResetModel()

    def _add_risk(self):
        dlg = RiskDialog(self)
        if dlg.exec():
            risk = ProjectRisk(
                project_id=self.project.id,
                priority=dlg.spn_priority.value(),
                risk_type=dlg.cmb_type.currentText().strip(),
                description=dlg.edt_description.toPlainText().strip(),
                scenario=dlg.edt_scenario.toPlainText().strip(),
                probability=dlg.cmb_probability.currentText().strip(),
                impact=dlg.cmb_impact.currentText().strip(),
                mitigation_plan=dlg.edt_mitigation.toPlainText().strip(),
                contingency_plan=dlg.edt_contingency.toPlainText().strip(),
                responsible=dlg.edt_responsible.text().strip(),
                deadline=dlg.dt_deadline.date().toPyDate() if dlg.dt_deadline.date().year() > 1900 else None,
                execution_status=dlg.cmb_status.currentText().strip(),
            )
            self.db.add(risk)
            self.db.commit()
            self._reload()

    def _edit_risk(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "Внимание", "Выберите риск")
            return
        risk = self.model.risks[rows[0].row()]
        dlg = RiskDialog(self, risk)
        if dlg.exec():
            risk.priority = dlg.spn_priority.value()
            risk.risk_type = dlg.cmb_type.currentText().strip()
            risk.description = dlg.edt_description.toPlainText().strip()
            risk.scenario = dlg.edt_scenario.toPlainText().strip()
            risk.probability = dlg.cmb_probability.currentText().strip()
            risk.impact = dlg.cmb_impact.currentText().strip()
            risk.mitigation_plan = dlg.edt_mitigation.toPlainText().strip()
            risk.contingency_plan = dlg.edt_contingency.toPlainText().strip()
            risk.responsible = dlg.edt_responsible.text().strip()
            risk.deadline = dlg.dt_deadline.date().toPyDate() if dlg.dt_deadline.date().year() > 1900 else None
            risk.execution_status = dlg.cmb_status.currentText().strip()
            self.db.commit()
            self._reload()

    def _delete_risk(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        risk = self.model.risks[rows[0].row()]
        reply = QMessageBox.question(self, "Подтверждение",
                                      f"Удалить риск '{risk.description[:50]}...'?" if len(risk.description or "") > 50 else f"Удалить риск?")
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete(risk)
            self.db.commit()
            self._reload()

    def _fill_from_template(self):
        """Заполняет 5 типовых рисков из Паспорта 'Первый завод'."""
        if self.project.risks:
            reply = QMessageBox.question(
                self, "Подтверждение",
                "В проекте уже есть риски. Заменить их шаблонными?"
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        for risk in list(self.project.risks):
            self.db.delete(risk)
        self.db.commit()

        template = [
            (1, "Финансовый",
             "Кассовый разрыв (при закупке ТМЦ, оплате субподрядных работ, услуг)",
             "Срыв сроков поставки, штрафные санкции Заказчика, увеличение цен",
             "Низкая", "Высокое",
             "Максимально применять ('зеркалить') условия договора с Заказчиком в договорах с поставщиками",
             "Наличие альтернативного источника свободных кредитных средств",
             "Директор, Начальник ОМТС"),
            (2, "Производственный",
             "Срыв сроков этапов проекта из-за сложности проекта, высокой загрузки ресурсов",
             "Невыполнение этапов календарного графика, штрафные санкции Заказчика",
             "Низкая", "Высокое",
             "Снизить объемы загрузки ресурсов. Увеличить частоту мониторинга (ГИП)",
             "Применить дипломатические усилия к Заказчику для урегулирования расхождений",
             "Директор производства, ГИП"),
            (3, "Снабжение",
             "Поставка Поставщиками некачественных ТМЦ",
             "Выявление несоответствия ТМЦ, замена, срыв сроков",
             "Средняя", "Среднее",
             "Определить перечень критичных ТМЦ. Включить дополнительный контроль качества",
             "Принять меры по оперативной замене некачественных ТМЦ",
             "Директор производства, ГИП, Начальник ОМТС"),
            (4, "Снабжение",
             "Срыв сроков поставки ТМЦ Поставщиками",
             "Срыв сроков Поставщиком, срыв сроков проекта",
             "Низкая", "Среднее",
             "Обеспечить запас времени при закупках критичных ТМЦ. Конкурентный выбор Поставщиков",
             "Принять меры по урегулированию новых сроков с Заказчиком",
             "Начальник ОМТС, ГИП"),
            (5, "Производственный",
             "Попытки Заказчика по изменению параметров оборудования в ТЗ",
             "Нет документарных свидетельств изменений ТЗ и сроков",
             "Средняя", "Среднее",
             "Настаивать на внесении изменений в договор (ТЗ), по срокам и компенсации",
             "Принять дипломатические усилия для урегулирования расхождений",
             "Директор, ГИП"),
        ]

        for priority, rtype, desc, scenario, prob, impact, mitigation, contingency, responsible in template:
            risk = ProjectRisk(
                project_id=self.project.id,
                priority=priority,
                risk_type=rtype,
                description=desc,
                scenario=scenario,
                probability=prob,
                impact=impact,
                mitigation_plan=mitigation,
                contingency_plan=contingency,
                responsible=responsible,
                execution_status="Открыт",
            )
            self.db.add(risk)

        self.db.commit()
        self._reload()
        QMessageBox.information(self, "Готово", "Добавлено 5 типовых рисков из Паспорта 'Первый завод'")