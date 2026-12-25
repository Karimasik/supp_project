from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTextBrowser, QLabel
from PyQt6.QtCore import Qt


class ManualView(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        layout.addWidget(QLabel("<h1>📖 Руководство пользователя СУПП</h1>"))

        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setHtml(
            """
            <style>
                body { font-family: 'Segoe UI', sans-serif; font-size: 14px; line-height: 1.6; color: #334155; }
                h2 { color: #3b82f6; border-bottom: 1px solid #e2e8f0; padding-bottom: 5px; }
                code { background-color: #f1f5f9; padding: 2px 6px; border-radius: 4px; color: #ef4444; }
            </style>
            <h2>🚀 Начало работы</h2>
            <p>Добро пожаловать в <b>СУПП</b> (Система управления портфелем проектов).</p>
            <ul>
                <li><b>Реестр проектов:</b> Создавайте, редактируйте и отслеживайте статусы проектов. Нажмите <code>Delete</code> для удаления.</li>
                <li><b>Каталог оборудования:</b> Формируйте иерархическую структуру узлов и деталей. Поддерживается вложенность любой глубины.</li>
                <li><b>Импорт:</b> Поддерживается загрузка данных из файлов <code>.xlsx</code> и <code>.xlsm</code> (с макросами VBA).</li>
            </ul>
            <h2>⌨️ Горячие клавиши</h2>
            <ul>
                <li><code>Delete</code> — Удалить выбранный проект в реестре.</li>
                <li><code>Enter</code> — Открыть карточку выбранного проекта.</li>
            </ul>
        """
        )
        browser.setStyleSheet(
            "background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 15px;"
        )
        layout.addWidget(browser)