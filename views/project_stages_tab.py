# views/project_stages_tab.py
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableView,
                              QPushButton, QLabel, QHeaderView, QMessageBox,
                              QDialog, QFormLayout, QLineEdit, QSpinBox,
                              QDateEdit, QTextEdit, QComboBox)
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QDate
from PyQt6.QtGui import QColor, QBrush
from sqlalchemy.orm import Session

from models import Project, ProjectStage


class StagesTableModel(QAbstractTableModel):
    HEADERS = ["№", "Этап", "Ответственный", "% влияния", "План начало",
               "План конец", "Прогноз конец", "Факт начало", "Готовность",
               "Статус", "Отклонение", "Следующее действие"]

    def __init__(self, project: Project):
        super().__init__()
        self.project = project

    @property
    def stages(self):
        return self.project.stages

    def rowCount(self, parent=QModelIndex()):
        return len(self.stages)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        stage = self.stages[index.row()]
        col = index.column()

        def fmt_date(d):
            return d.strftime("%d.%m.%Y") if d else "—"

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0: return str(stage.priority or index.row() + 1)
            if col == 1: return stage.name
            if col == 2: return stage.responsible or "—"
            if col == 3: return f"{stage.influence_percent:.0f}%"
            if col == 4: return fmt_date(stage.planned_start)
            if col == 5: return fmt_date(stage.planned_end)
            if col == 6: return fmt_date(stage.forecast_end)
            if col == 7: return fmt_date(stage.fact_start)
            if col == 8: return f"{stage.readiness or 0}%"
            if col == 9: return stage.status or "—"
            if col == 10: return f"{stage.deviation_days} дн." if stage.deviation_days else "—"
            if col == 11: return stage.next_action or "—"

        if role == Qt.ItemDataRole.BackgroundRole:
            color = stage.health_color
            color_value = color.value if hasattr(color, "value") else color
            if color_value == "🔴":
                return QBrush(QColor(255, 200, 200))
            elif color_value == "🟡":
                return QBrush(QColor(255, 245, 200))
        return None


class StageDialog(QDialog):
    def __init__(self, parent=None, stage: ProjectStage = None):
        super().__init__(parent)
        self.stage = stage
        self.setWindowTitle("Новый этап" if not stage else "Редактирование этапа")
        self.setMinimumWidth(600)
        self._init_ui()

    def _init_ui(self):
        layout = QFormLayout(self)

        self.spn_priority = QSpinBox()
        self.spn_priority.setRange(1, 100)
        self.spn_priority.setValue(1)

        self.edt_name = QLineEdit()
        self.edt_name.setPlaceholderText("Разработка РКД")

        self.edt_responsible = QLineEdit()
        self.edt_responsible.setPlaceholderText("ГИП и ОГК")

        self.spn_influence = QSpinBox()
        self.spn_influence.setRange(0, 100)
        self.spn_influence.setSuffix(" %")
        self.spn_influence.setValue(20)

        self.dt_planned_start = QDateEdit()
        self.dt_planned_start.setCalendarPopup(True)
        self.dt_planned_start.setDate(QDate.currentDate())

        self.dt_planned_end = QDateEdit()
        self.dt_planned_end.setCalendarPopup(True)
        self.dt_planned_end.setDate(QDate.currentDate().addMonths(3))

        self.dt_forecast_start = QDateEdit()
        self.dt_forecast_start.setCalendarPopup(True)

        self.dt_forecast_end = QDateEdit()
        self.dt_forecast_end.setCalendarPopup(True)

        self.dt_fact_start = QDateEdit()
        self.dt_fact_start.setCalendarPopup(True)

        self.dt_fact_end = QDateEdit()
        self.dt_fact_end.setCalendarPopup(True)

        self.spn_risk_boundary = QSpinBox()
        self.spn_risk_boundary.setRange(1, 60)
        self.spn_risk_boundary.setSuffix(" дней")
        self.spn_risk_boundary.setValue(7)

        self.spn_readiness = QSpinBox()
        self.spn_readiness.setRange(0, 100)
        self.spn_readiness.setSuffix(" %")

        self.cmb_status = QComboBox()
        self.cmb_status.setEditable(True)
        self.cmb_status.addItems(["Не начато", "В работе", "Завершено", "Приостановлено"])

        self.edt_blocker = QLineEdit()
        self.edt_next_action = QTextEdit()
        self.edt_next_action.setMaximumHeight(80)

        layout.addRow("Приоритет:", self.spn_priority)
        layout.addRow("Название этапа:", self.edt_name)
        layout.addRow("Ответственный:", self.edt_responsible)
        layout.addRow("% влияния:", self.spn_influence)
        layout.addRow("План начало:", self.dt_planned_start)
        layout.addRow("План конец:", self.dt_planned_end)
        layout.addRow("Прогноз начало:", self.dt_forecast_start)
        layout.addRow("Прогноз конец:", self.dt_forecast_end)
        layout.addRow("Факт начало:", self.dt_fact_start)
        layout.addRow("Факт конец:", self.dt_fact_end)
        layout.addRow("Горизонт риска:", self.spn_risk_boundary)
        layout.addRow("Готовность:", self.spn_readiness)
        layout.addRow("Статус:", self.cmb_status)
        layout.addRow("Блокер:", self.edt_blocker)
        layout.addRow("Следующее действие:", self.edt_next_action)

        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Сохранить")
        self.btn_cancel = QPushButton("Отмена")
        self.btn_save.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_cancel)
        layout.addRow(btn_layout)

        if self.stage:
            self.spn_priority.setValue(self.stage.priority or 1)
            self.edt_name.setText(self.stage.name or "")
            self.edt_responsible.setText(self.stage.responsible or "")
            self.spn_influence.setValue(int(self.stage.influence_percent or 0))
            if self.stage.planned_start:
                self.dt_planned_start.setDate(QDate(self.stage.planned_start.year,
                                                     self.stage.planned_start.month,
                                                     self.stage.planned_start.day))
            if self.stage.planned_end:
                self.dt_planned_end.setDate(QDate(self.stage.planned_end.year,
                                                   self.stage.planned_end.month,
                                                   self.stage.planned_end.day))
            if self.stage.forecast_start:
                self.dt_forecast_start.setDate(QDate(self.stage.forecast_start.year,
                                                      self.stage.forecast_start.month,
                                                      self.stage.forecast_start.day))
            if self.stage.forecast_end:
                self.dt_forecast_end.setDate(QDate(self.stage.forecast_end.year,
                                                    self.stage.forecast_end.month,
                                                    self.stage.forecast_end.day))
            if self.stage.fact_start:
                self.dt_fact_start.setDate(QDate(self.stage.fact_start.year,
                                                  self.stage.fact_start.month,
                                                  self.stage.fact_start.day))
            if self.stage.fact_end:
                self.dt_fact_end.setDate(QDate(self.stage.fact_end.year,
                                                self.stage.fact_end.month,
                                                self.stage.fact_end.day))
            self.spn_risk_boundary.setValue(self.stage.risk_boundary_days or 7)
            self.spn_readiness.setValue(self.stage.readiness or 0)
            idx = self.cmb_status.findText(self.stage.status or "")
            if idx >= 0:
                self.cmb_status.setCurrentIndex(idx)
            else:
                self.cmb_status.setEditText(self.stage.status or "")
            self.edt_blocker.setText(self.stage.blocker or "")
            self.edt_next_action.setPlainText(self.stage.next_action or "")


class ProjectStagesTab(QWidget):
    def __init__(self, project: Project, db: Session):
        super().__init__()
        self.project = project
        self.db = db
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        header = QLabel("<h3>📋 Ключевые этапы проекта</h3>")
        layout.addWidget(header)

        info = QLabel("<i>🟢 Всё по плану | 🟡 Отставание до горизонта риска | 🔴 Риск срыва сроков</i>")
        info.setStyleSheet("color: #555; padding: 5px;")
        layout.addWidget(info)

        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("➕ Добавить этап")
        self.btn_add_template = QPushButton("📋 Заполнить из шаблона (Первый завод)")
        self.btn_edit = QPushButton("✏ Редактировать")
        self.btn_delete = QPushButton("🗑 Удалить")
        self.btn_refresh = QPushButton("🔄 Обновить")

        for btn in (self.btn_add, self.btn_add_template, self.btn_edit,
                    self.btn_delete, self.btn_refresh):
            btn.setStyleSheet("padding: 8px 14px;")

        self.btn_add.clicked.connect(self._add_stage)
        self.btn_add_template.clicked.connect(self._fill_from_template)
        self.btn_edit.clicked.connect(self._edit_stage)
        self.btn_delete.clicked.connect(self._delete_stage)
        self.btn_refresh.clicked.connect(self._reload)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_add_template)
        btn_layout.addWidget(self.btn_edit)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.model = StagesTableModel(self.project)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("font-size: 12px;")
        self.table.doubleClicked.connect(self._edit_stage)
        layout.addWidget(self.table)

    def _reload(self):
        self.db.refresh(self.project)
        self.model.beginResetModel()
        self.model.endResetModel()

    def _add_stage(self):
        dlg = StageDialog(self)
        if dlg.exec():
            stage = ProjectStage(
                project_id=self.project.id,
                priority=dlg.spn_priority.value(),
                name=dlg.edt_name.text().strip(),
                responsible=dlg.edt_responsible.text().strip(),
                influence_percent=dlg.spn_influence.value(),
                planned_start=dlg.dt_planned_start.date().toPyDate(),
                planned_end=dlg.dt_planned_end.date().toPyDate(),
                forecast_start=dlg.dt_forecast_start.date().toPyDate() if dlg.dt_forecast_start.date().year() > 1900 else None,
                forecast_end=dlg.dt_forecast_end.date().toPyDate() if dlg.dt_forecast_end.date().year() > 1900 else None,
                fact_start=dlg.dt_fact_start.date().toPyDate() if dlg.dt_fact_start.date().year() > 1900 else None,
                fact_end=dlg.dt_fact_end.date().toPyDate() if dlg.dt_fact_end.date().year() > 1900 else None,
                risk_boundary_days=dlg.spn_risk_boundary.value(),
                readiness=dlg.spn_readiness.value(),
                status=dlg.cmb_status.currentText().strip(),
                blocker=dlg.edt_blocker.text().strip(),
                next_action=dlg.edt_next_action.toPlainText().strip(),
            )
            self.db.add(stage)
            self.db.commit()
            self._reload()

    def _edit_stage(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, "Внимание", "Выберите этап")
            return
        stage = self.model.stages[rows[0].row()]
        dlg = StageDialog(self, stage)
        if dlg.exec():
            stage.priority = dlg.spn_priority.value()
            stage.name = dlg.edt_name.text().strip()
            stage.responsible = dlg.edt_responsible.text().strip()
            stage.influence_percent = dlg.spn_influence.value()
            stage.planned_start = dlg.dt_planned_start.date().toPyDate()
            stage.planned_end = dlg.dt_planned_end.date().toPyDate()
            stage.forecast_start = dlg.dt_forecast_start.date().toPyDate() if dlg.dt_forecast_start.date().year() > 1900 else None
            stage.forecast_end = dlg.dt_forecast_end.date().toPyDate() if dlg.dt_forecast_end.date().year() > 1900 else None
            stage.fact_start = dlg.dt_fact_start.date().toPyDate() if dlg.dt_fact_start.date().year() > 1900 else None
            stage.fact_end = dlg.dt_fact_end.date().toPyDate() if dlg.dt_fact_end.date().year() > 1900 else None
            stage.risk_boundary_days = dlg.spn_risk_boundary.value()
            stage.readiness = dlg.spn_readiness.value()
            stage.status = dlg.cmb_status.currentText().strip()
            stage.blocker = dlg.edt_blocker.text().strip()
            stage.next_action = dlg.edt_next_action.toPlainText().strip()
            self.db.commit()
            self._reload()

    def _delete_stage(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        stage = self.model.stages[rows[0].row()]
        reply = QMessageBox.question(self, "Подтверждение",
                                      f"Удалить этап '{stage.name}'?")
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete(stage)
            self.db.commit()
            self._reload()

    def _fill_from_template(self):
        """Заполняет этапы из шаблона 'Первый завод' из Паспорта."""
        if self.project.stages:
            reply = QMessageBox.question(
                self, "Подтверждение",
                "В проекте уже есть этапы. Заменить их шаблонными?"
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        # Удаляем существующие
        for stage in list(self.project.stages):
            self.db.delete(stage)
        self.db.commit()

        # Шаблон из твоего Паспорта
        template = [
            (1, "Разработка РКД", "ГИП и ОГК", 15, "01.04.2026", "25.11.2026", 70, "В работе",
             "Еженедельно контроль графика проекта"),
            (2, "Закупка оборудования", "ГИП и ОМТС", 20, "05.10.2026", "20.04.2027", 50, "В работе",
             "Контроль сроков поставки критичных ТМЦ"),
            (3, "Изготовление", "ГИП и производство", 50, "07.10.2026", "10.04.2027", 15, "В работе",
             "Планирование загрузки персонала и станочного парка"),
            (4, "Испытания", "ГИП и производство", 10, "10.04.2027", "20.04.2027", 0, "Не начато", ""),
            (5, "Упаковка и отгрузка", "ГИП и производство", 5, "20.04.2027", "30.04.2027", 0, "Не начато", ""),
        ]

        from datetime import datetime
        for priority, name, resp, influence, plan_start, plan_end, readiness, status, action in template:
            stage = ProjectStage(
                project_id=self.project.id,
                priority=priority,
                name=name,
                responsible=resp,
                influence_percent=influence,
                planned_start=datetime.strptime(plan_start, "%d.%m.%Y").date(),
                planned_end=datetime.strptime(plan_end, "%d.%m.%Y").date(),
                readiness=readiness,
                status=status,
                risk_boundary_days=7,
                next_action=action,
            )
            self.db.add(stage)

        self.db.commit()
        self._reload()
        QMessageBox.information(self, "Готово", "Добавлено 5 типовых этапов из шаблона 'Первый завод'")