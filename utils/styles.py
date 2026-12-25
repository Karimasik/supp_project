APP_STYLE = """
/* === ГЛОБАЛЬНЫЕ НАСТРОЙКИ === */
QWidget {
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
    color: #1e293b; /* Темно-серый, не черный */
    background-color: #f8fafc; /* Очень светлый серо-голубой фон */
}

QMainWindow, QDialog {
    background-color: #f8fafc;
}

/* === КНОПКИ === */
QPushButton {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 500;
    color: #334155;
}
QPushButton:hover {
    background-color: #f1f5f9;
    border-color: #94a3b8;
}
QPushButton:pressed {
    background-color: #e2e8f0;
}
QPushButton#PrimaryButton {
    background-color: #3b82f6; /* Яркий синий */
    color: white;
    border: 1px solid #2563eb;
}
QPushButton#PrimaryButton:hover {
    background-color: #2563eb;
}
QPushButton#DangerButton {
    background-color: #ef4444;
    color: white;
    border: 1px solid #dc2626;
}

/* === ТАБЛИЦЫ И ДЕРЕВЬЯ === */
QTableView, QTableWidget, QTreeView, QTreeWidget {
    background-color: #ffffff;
    alternate-background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    gridline-color: #f1f5f9;
    selection-background-color: #dbeafe; /* Светло-синий при выделении */
    selection-color: #1e3a8a;
    padding: 4px;
}
QHeaderView::section {
    background-color: #f8fafc;
    color: #64748b;
    font-weight: 600;
    padding: 10px;
    border: none;
    border-bottom: 2px solid #e2e8f0;
    border-right: 1px solid #f1f5f9;
}

/* === ПОЛЯ ВВОДА === */
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox, QTextEdit {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 12px;
    selection-background-color: #3b82f6;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
    border: 1px solid #3b82f6;
    outline: none;
}

/* === ВКЛАДКИ === */
QTabWidget::pane {
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    background-color: #ffffff;
    top: -1px;
}
QTabBar::tab {
    background-color: transparent;
    color: #64748b;
    padding: 10px 20px;
    border-bottom: 2px solid transparent;
    font-weight: 500;
}
QTabBar::tab:selected {
    color: #3b82f6;
    border-bottom: 2px solid #3b82f6;
}
QTabBar::tab:hover:!selected {
    color: #334155;
    background-color: #f1f5f9;
    border-radius: 6px 6px 0 0;
}

/* === ГРУППЫ И СКРОЛЛ === */
QGroupBox {
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    margin-top: 16px;
    padding-top: 16px;
    font-weight: 600;
    color: #334155;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #3b82f6;
}

QScrollBar:vertical {
    border: none;
    background: #f1f5f9;
    width: 10px;
    border-radius: 5px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #cbd5e1;
    border-radius: 5px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #94a3b8;
}
"""