from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PyQt6.QtCore import Qt


class AboutView(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Логотип / Заголовок
        title = QLabel("СУПП v2.0")
        title.setStyleSheet(
            "font-size: 36px; font-weight: 800; color: #0f172a; margin-bottom: 10px;"
        )
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Система Управления Портфелем Проектов")
        subtitle.setStyleSheet("font-size: 18px; color: #64748b; margin-bottom: 30px;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        # Инфо
        info = QLabel(
            "Разработано с ❤️ для оптимизации инженерных и производственных процессов.\n"
            "Технологический стек: PyQt6, SQLAlchemy 2.0, Pandas, PyQtGraph.\n"
            "© 2026 Karimasik. Все права защищены."
        )
        info.setStyleSheet("font-size: 14px; color: #475569; line-height: 1.8;")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info)

        layout.addSpacing(30)

        # Кнопка
        btn = QPushButton("Проверить обновления")
        btn.setObjectName("PrimaryButton")
        btn.setFixedWidth(200)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)