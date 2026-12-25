# views/project_detail_view.py
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QTabWidget, QLabel,
                              QHBoxLayout, QPushButton)
from sqlalchemy.orm import Session

from models import Project
from views.project_control_panel_tab import ProjectControlPanelTab
from views.project_passport_tab import ProjectPassportTab
from views.project_equipment_tab import ProjectEquipmentTab
from views.project_stages_tab import ProjectStagesTab
from views.project_payments_tab import ProjectPaymentsTab
from views.project_risks_tab import ProjectRisksTab
from views.project_schedule_tab import ProjectScheduleTab
from views.project_finance_tab import ProjectFinanceTab


class ProjectDetailView(QDialog):
    def __init__(self, project_id: int, db: Session, parent=None):
        super().__init__(parent)
        self.project_id = project_id
        self.db = db
        self.project = self.db.query(Project).get(project_id)
        self.setWindowTitle(f"Проект: {self.project.name} ({self.project.code})")
        self.setMinimumSize(1300, 850)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Шапка
        header = QHBoxLayout()
        title = QLabel(f"<h2>{self.project.name}</h2>")
        header.addWidget(title)
        header.addStretch()

        self.lbl_health = QLabel()
        self.lbl_health.setStyleSheet("font-size: 18px; font-weight: bold; padding: 10px;")
        self._update_health_label()
        header.addWidget(self.lbl_health)
        layout.addLayout(header)

        # Вкладки
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabBar::tab { padding: 10px 20px; font-size: 12px; }
            QTabBar::tab:selected { background-color: #3498db; color: white; }
        """)

        # ⭐ 1. ПУЛЬТ УПРАВЛЕНИЯ (первая вкладка!)
        self.control_panel = ProjectControlPanelTab(self.project, self.db)
        self.tabs.addTab(self.control_panel, "📊 Пульт управления")

        # 2. Паспорт (реквизиты)
        self.passport_tab = ProjectPassportTab(self.project, self.db)
        self.tabs.addTab(self.passport_tab, "📋 Паспорт")

        # 3. Этапы
        self.stages_tab = ProjectStagesTab(self.project, self.db)
        self.tabs.addTab(self.stages_tab, "📅 Этапы")

        # 4. Платежи
        self.payments_tab = ProjectPaymentsTab(self.project, self.db)
        self.tabs.addTab(self.payments_tab, "💳 Платежи")

        # 5. Риски
        self.risks_tab = ProjectRisksTab(self.project, self.db)
        self.tabs.addTab(self.risks_tab, "⚠️ Риски")

        # 6. Оборудование
        self.equipment_tab = ProjectEquipmentTab(self.project, self.db)
        self.tabs.addTab(self.equipment_tab, "🔧 Оборудование")

        # 7. График (Ганта)
        self.schedule_tab = ProjectScheduleTab(self.project, self.db)
        self.tabs.addTab(self.schedule_tab, "📈 График")

        # 8. Финансы
        self.finance_tab = ProjectFinanceTab(self.project, self.db)
        self.tabs.addTab(self.finance_tab, "💰 Финансы")

        # 9. Расчеты и документы - создать наверное


        layout.addWidget(self.tabs)

        # Кнопка закрытия
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.btn_close = QPushButton("Закрыть")
        self.btn_close.setStyleSheet("padding: 10px 25px;")
        self.btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_close)
        layout.addLayout(btn_layout)

    def _update_health_label(self):
        from utils.health_calculator import calculate_project_health
        health = calculate_project_health(self.project)
        color_map = {
            "🟢": ("#27ae60", "Проект в норме"),
            "🟡": ("#f39c12", "Требует внимания"),
            "🔴": ("#e74c3c", "Критическая ситуация"),
        }
        color, text = color_map.get(health.value, ("#95a5a6", "—"))
        self.lbl_health.setStyleSheet(f"""
            font-size: 16px; font-weight: bold; padding: 10px 20px;
            background-color: {color}; color: white; border-radius: 5px;
        """)
        self.lbl_health.setText(f"{health.value} {text}")