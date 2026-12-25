# views/project_detail_view.py
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QTabWidget, QLabel,
                              QApplication, QHBoxLayout, QPushButton, QWidget, QScrollArea)
from PyQt6.QtCore import Qt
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
        # Разрешаем разворачивание на весь экран и перемещение
        # Стандартное поведение окна Windows: можно сворачивать, разворачивать, закрывать
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.WindowMinMaxButtonsHint |
            Qt.WindowType.WindowCloseButtonHint |
            Qt.WindowType.WindowTitleHint
        )

        self.project_id = project_id
        self.db = db
        self.project = self.db.get(Project, project_id)
        self.setWindowTitle(
            f"🚀 {self.project.name} ({self.project.code or 'Без шифра'})"
        )
        # Адаптивный размер: 80% от экрана, но не меньше 1200x800
        screen = QApplication.primaryScreen().geometry()
        width = int(screen.width() * 0.8)
        height = int(screen.height() * 0.8)
        self.resize(max(width, 800), max(height, 600))

        # Центрируем окно на экране
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Шапка (Header)
        header = QWidget()
        header.setStyleSheet(
            "background-color: #ffffff; border-bottom: 1px solid #e2e8f0; padding: 15px;"
        )
        header_layout = QHBoxLayout(header)

        title = QLabel(f"<h2 style='margin:0; color:#0f172a;'>{self.project.name}</h2>")
        header_layout.addWidget(title)
        header_layout.addStretch()

        self.lbl_health = QLabel()
        self.lbl_health.setStyleSheet(
            "padding: 8px 16px; border-radius: 20px; font-weight: bold; color: white;"
        )
        self._update_health_label()
        header_layout.addWidget(self.lbl_health)
        layout.addWidget(header)

        # Вкладки с отступами
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)  # Делает вкладки плоскими и современными
        self.tabs.setStyleSheet(
            """
            QTabWidget::pane { border: none; background-color: #f8fafc; }
            QTabBar::tab { 
                background-color: transparent; color: #64748b; 
                padding: 12px 24px; font-size: 13px; font-weight: 600; 
                border-bottom: 3px solid transparent; 
            }
            QTabBar::tab:selected { color: #3b82f6; border-bottom: 3px solid #3b82f6; }
            QTabBar::tab:hover:!selected { color: #334155; background-color: #f1f5f9; border-radius: 6px 6px 0 0; }
        """
        )

        # Скроллируемая область для вкладок, чтобы ничего не обрезалось
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        tabs_container = QWidget()
        tabs_layout = QVBoxLayout(tabs_container)
        tabs_layout.setContentsMargins(15, 15, 15, 15)
        tabs_layout.addWidget(self.tabs)

        scroll.setWidget(tabs_container)
        layout.addWidget(scroll)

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
            "🟢": ("#10b981", "Проект в норме"),
            "🟡": ("#f59e0b", "Требует внимания"),
            "🔴": ("#ef4444", "Критическая ситуация"),
        }
        color, text = color_map.get(health.value, ("#94a3b8", "—"))
        self.lbl_health.setStyleSheet(
            f"background-color: "
            f"{color}; color: white; border-radius: 20px; padding: 8px 16px; font-weight: 600; font-size: 13px;"
        )
        self.lbl_health.setText(f"{health.value} {text}")