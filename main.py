# main.py (ОБНОВЛЁННАЯ ВЕРСИЯ)
import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QHBoxLayout, QListWidget, QListWidgetItem,
    QStackedWidget, QLabel, QStatusBar,
    QVBoxLayout, QFileDialog, QMessageBox, QPushButton
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from database import init_db, SessionLocal
from views.catalog_view import CatalogView
from views.resources_view import ResourcesView
from utils.excel_importer import import_from_file

# main.py — в начало файла, где импорты
from views.registry_view import RegistryView

from views.dashboard_view import DashboardView
from views.resource_matrix_view import ResourceMatrixView

from views.consolidated_finance_view import ConsolidatedFinanceView
from views.settings_view import SettingsView
from utils.backup import create_backup, cleanup_old_backups

from pathlib import Path
from PyQt6.QtGui import QIcon

from utils.styles import APP_STYLE

def resource_path(relative_path):
    """Возвращает путь к ресурсу для Python и PyInstaller."""

    if hasattr(sys, "_MEIPASS"):
        base_path = Path(sys._MEIPASS)
    else:
        base_path = Path(__file__).resolve().parent

    return str(base_path / relative_path)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # Разрешаем сворачивание, разворачивание и закрытие
        self.setWindowFlags(
            Qt.WindowType.Window | Qt.WindowType.WindowMinMaxButtonsHint | Qt.WindowType.WindowCloseButtonHint
        )
        icon_path = resource_path(
            "assets/favicon.ico"
        )

        self.setWindowIcon(
            QIcon(icon_path)
        )
        self.setWindowTitle("СУПП — Система управления портфелем проектов")
        self.setMinimumSize(1280, 800)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ===== SIDEBAR =====
        self.sidebar = QListWidget()
        self.sidebar.setFixedWidth(240)
        self.sidebar.setFont(QFont("Segoe UI", 11))
        self.sidebar.setStyleSheet(
            """
            QListWidget {
                background-color: #2c3e50;
                color: white;
                border: none;
            }
            QListWidget::item {
                padding: 15px 20px;
                border-bottom: 1px solid #34495e;
            }
            QListWidget::item:selected {
                background-color: #3498db;
            }
            QListWidget::item:hover {
                background-color: #34495e;
            }
        """
        )

        menu_items = [
            ("📁  Реестр проектов", "registry"),
            ("🔧  Каталог оборудования", "catalog"),
            ("👥  Сотрудники", "resources"),
            ("📈  Дашборд портфеля", "portfolio_dashboard"),
            ("🔥  Матрица ресурсов", "resource_matrix"),
            ("💰  Консолидированные финансы", "consolidated_finance"),
            ("📥  Импорт из Excel", "import_excel"),
            ("⚙️  Настройки", "settings"),
            ("📖  Руководство", "manual"),  # <-- НОВОЕ
            ("ℹ️  О программе", "about"),
        ]

        for text, key in menu_items:
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.sidebar.addItem(item)

        self.sidebar.currentRowChanged.connect(self.switch_page)

        # ===== STACK =====
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background-color: #ecf0f1; color: #2c3e50;")

        # Реальные виджеты (пока создаём только для Этапа 2)
        self.pages = {}

        # Заглушки для остальных разделов
        placeholders = {
            "registry": "📁 Реестр проектов (Этап 3)",
            "portfolio_dashboard": "📈 Дашборд портфеля (Этап 5)",
            "resource_matrix": "🔥 Матрица ресурсов (Этап 5)",
            "consolidated_finance": "💰 Консолидированные финансы (Этап 6)",
            "settings": "⚙️ Настройки (Этап 6)",
        }

        for text, key in menu_items:
            if key == "catalog":
                page = CatalogView()
            elif key == "resources":
                page = ResourcesView()
            elif key == "registry":
                page = RegistryView()
            elif key == "portfolio_dashboard":
                page = DashboardView()
            elif key == "resource_matrix":
                page = ResourceMatrixView()
            elif key == "consolidated_finance":
                page = ConsolidatedFinanceView()  # ← НОВОЕ
            elif key == "settings":
                page = SettingsView()  # ← НОВОЕ
            elif key == "import_excel":
                page = self._create_import_page()
            elif key == "manual":
                from views.manual_view import ManualView
                page = ManualView()
            elif key == "about":
                from views.about_view import AboutView
                page = AboutView()
            else:
                page = QLabel(placeholders.get(key, text))
                page.setAlignment(Qt.AlignmentFlag.AlignCenter)
                page.setFont(QFont("Segoe UI", 16))

            self.stack.addWidget(page)
            self.pages[key] = page

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.stack, 1)

        # ===== STATUS BAR =====
        self.statusBar().showMessage("Готово | Локальная база данных")
        self.statusBar().setFont(QFont("Segoe UI", 9))

        self.sidebar.setCurrentRow(0)  # Сразу открываем Реестр проектов

    def _create_import_page(self):
        """Страница импорта Excel."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("<h2>📥 Импорт данных из Excel</h2>")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        desc = QLabel(
            "Загрузите файл <b>«Калькуляция.xlsx»</b><br>"
            "Система импортирует:<br>"
            "• Справочник материалов (цены за кг)<br>"
            "• Иерархию узлов и деталей<br>"
            "• Данные калькуляции (вес, нормочасы, субподряд)"
        )
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setStyleSheet("font-size: 13px; padding: 20px;")
        layout.addWidget(desc)

        btn = QPushButton("📂 Выбрать файл и импортировать")
        btn.setStyleSheet(
            """
            QPushButton {
                background-color: #2980b9; color: white;
                padding: 15px 30px; font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background-color: #3498db; }
        """
        )
        btn.clicked.connect(self._import_excel)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.import_status = QLabel("")
        self.import_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.import_status.setStyleSheet(
            "font-size: 12px; color: #27ae60; padding: 20px;"
        )
        layout.addWidget(self.import_status)

        return page

    def _import_excel(self):
        """Диалог выбора файла и импорт."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл калькуляции", "",
            "Excel файлы (*.xlsx);;Все файлы (*)"
        )
        if not file_path:
            return

        try:
            db = SessionLocal()
            stats = import_from_file(file_path, db)
            db.close()

            msg = (f"✅ Импорт завершён!\n\n"
                   f"• Узлов: {stats['nodes']}\n"
                   f"• Деталей: {stats['parts']}\n"
                   f"• Материалов: {stats['materials']}")
            if stats['errors']:
                msg += f"\n\n⚠ Ошибки:\n" + "\n".join(stats['errors'][:5])

            QMessageBox.information(self, "Результат импорта", msg)
            self.import_status.setText(f"Последний импорт: {file_path.split('/')[-1]}")

            # Обновляем каталог
            if "catalog" in self.pages:
                self.pages["catalog"]._load_tree()

        except Exception as e:
            QMessageBox.critical(self, "Ошибка импорта", str(e))

    def switch_page(self, index):
        if index >= 0:
            self.stack.setCurrentIndex(index)

    def closeEvent(self, event):
        """Обработка закрытия окна — создаём бэкап."""
        try:
            backup_path = create_backup()
            if backup_path:
                print(f"✓ Бэкап создан: {backup_path}")

            # Удаляем старые бэкапы (старше 30 дней)
            cleanup_old_backups(days_to_keep=30)
        except Exception as e:
            print(f"Ошибка при создании бэкапа: {e}")

        event.accept()

def main():
    init_db()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)

    app.setWindowIcon(
        QIcon(
            resource_path("assets/favicon.ico")
        )
    )

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

