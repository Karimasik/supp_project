APP_STYLE = """
QWidget {
    font-family: "Segoe UI";
    font-size: 14px;
    color: #263746;
}

QMainWindow {
    background-color: #F3F5F7;
}

QLineEdit,
QComboBox,
QDateEdit,
QSpinBox,
QDoubleSpinBox,
QTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #CBD3DB;
    border-radius: 5px;
    padding: 6px;
    min-height: 24px;
    selection-background-color: #3978B5;
}

QLineEdit:focus,
QComboBox:focus,
QDateEdit:focus,
QTextEdit:focus {
    border: 1px solid #3978B5;
}

QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #C7D0D9;
    border-radius: 5px;
    padding: 7px 14px;
    min-height: 24px;
}

QPushButton:hover {
    background-color: #E9EFF5;
    border-color: #3978B5;
}

QPushButton:pressed {
    background-color: #D9E5F0;
}

QPushButton:disabled {
    color: #9AA5AF;
    background-color: #EEF0F2;
}

QTableView,
QTableWidget,
QTreeView,
QTreeWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F7F9FB;
    gridline-color: #E0E5EA;
    border: 1px solid #D6DDE4;
    border-radius: 4px;
    selection-background-color: #DCE9F5;
    selection-color: #263746;
}

QHeaderView::section {
    background-color: #E9EEF3;
    color: #263746;
    padding: 8px;
    border: none;
    border-right: 1px solid #D6DDE4;
    border-bottom: 1px solid #D6DDE4;
    font-weight: 600;
}

QTabWidget::pane {
    border: 1px solid #D6DDE4;
    background-color: #FFFFFF;
}

QTabBar::tab {
    background-color: #E8EDF2;
    padding: 9px 15px;
    border: 1px solid #D6DDE4;
    border-bottom: none;
    min-height: 22px;
}

QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #245F96;
    font-weight: 600;
}

QGroupBox {
    border: 1px solid #D6DDE4;
    border-radius: 6px;
    margin-top: 12px;
    padding: 12px;
    font-weight: 600;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
}

QStatusBar {
    background-color: #E8EDF2;
    border-top: 1px solid #D6DDE4;
    font-size: 12px;
}
"""