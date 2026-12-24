# views/settings_view.py
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QFormLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox,
    QHBoxLayout
)
from PyQt6.QtCore import Qt
import json
import os

from database import BASE_DIR

SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")


class SettingsView(QWidget):
    """Окно настроек системы."""

    DEFAULT_SETTINGS = {
        "esn_rate": 0.196,  # 19.6%
        "overhead_rate": 2.50,  # 250%
        "profit_rate": 21.0,  # 2100%
        "vat_rate": 0.22,  # 22%
        "bank_service_rate": 0.0,  # 0%
        "default_hourly_rate": 1200,  # Средняя ставка, ₽/час
        "risk_boundary_stages": 7,  # Горизонт жёлтого по этапам, дней
        "risk_boundary_payments": 14,  # Горизонт жёлтого по платежам, дней
    }

    def __init__(self):
        super().__init__()
        self.settings = self._load_settings()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        # Заголовок
        layout.addWidget(QLabel("<h1>⚙️ Настройки системы</h1>"))

        # Группа «Финансовые коэффициенты»
        finance_group = QGroupBox("Финансовые коэффициенты (из «Калькуляции Сочи»)")
        finance_group.setStyleSheet(
            """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #3498db;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """
        )
        finance_form = QFormLayout()

        self.edt_esn = QLineEdit()
        self.edt_esn.setPlaceholderText("0.196 (19.6%)")
        self.edt_esn.setText(str(self.settings.get("esn_rate", 0.196)))

        self.edt_overhead = QLineEdit()
        self.edt_overhead.setPlaceholderText("2.50 (250%)")
        self.edt_overhead.setText(str(self.settings.get("overhead_rate", 2.50)))

        self.edt_profit = QLineEdit()
        self.edt_profit.setPlaceholderText("21.0 (2100%)")
        self.edt_profit.setText(str(self.settings.get("profit_rate", 21.0)))

        self.edt_vat = QLineEdit()
        self.edt_vat.setPlaceholderText("0.22 (22%)")
        self.edt_vat.setText(str(self.settings.get("vat_rate", 0.22)))

        self.edt_bank = QLineEdit()
        self.edt_bank.setPlaceholderText("0.0 (0%)")
        self.edt_bank.setText(str(self.settings.get("bank_service_rate", 0.0)))

        finance_form.addRow("ЕСН (%):", self.edt_esn)
        finance_form.addRow("Накладные расходы (%):", self.edt_overhead)
        finance_form.addRow("Прибыль (%):", self.edt_profit)
        finance_form.addRow("НДС (%):", self.edt_vat)
        finance_form.addRow("Услуги банка (%):", self.edt_bank)

        finance_group.setLayout(finance_form)
        layout.addWidget(finance_group)

        # Группа «Параметры ресурсов»
        resource_group = QGroupBox("Параметры ресурсов")
        resource_group.setStyleSheet(
            """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #27ae60;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """
        )
        resource_form = QFormLayout()

        self.edt_hourly_rate = QLineEdit()
        self.edt_hourly_rate.setPlaceholderText("1200 ₽/час")
        self.edt_hourly_rate.setText(
            str(self.settings.get("default_hourly_rate", 1200))
        )

        resource_form.addRow("Средняя часовая ставка (₽/час):", self.edt_hourly_rate)

        resource_group.setLayout(resource_form)
        layout.addWidget(resource_group)

        # Группа «Параметры рисков»
        risk_group = QGroupBox("Параметры рисков (горизонт жёлтого сигнала)")
        risk_group.setStyleSheet(
            """
            QGroupBox {
                font-weight: bold;
                border: 2px solid #e67e22;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 15px;
            }
        """
        )
        risk_form = QFormLayout()

        self.edt_risk_stages = QLineEdit()
        self.edt_risk_stages.setPlaceholderText("7 дней")
        self.edt_risk_stages.setText(str(self.settings.get("risk_boundary_stages", 7)))

        self.edt_risk_payments = QLineEdit()
        self.edt_risk_payments.setPlaceholderText("14 дней")
        self.edt_risk_payments.setText(
            str(self.settings.get("risk_boundary_payments", 14))
        )

        risk_form.addRow("По этапам (дней):", self.edt_risk_stages)
        risk_form.addRow("По платежам (дней):", self.edt_risk_payments)

        risk_group.setLayout(risk_form)
        layout.addWidget(risk_group)

        # Кнопки
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_reset = QPushButton("🔄 Сбросить по умолчанию")
        self.btn_reset.setStyleSheet("padding: 10px 20px;")
        self.btn_reset.clicked.connect(self._reset_defaults)

        self.btn_save = QPushButton("💾 Сохранить настройки")
        self.btn_save.setStyleSheet(
            """
            QPushButton {
                background-color: #27ae60; color: white;
                padding: 12px 25px; font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background-color: #229954; }
        """
        )
        self.btn_save.clicked.connect(self._save_settings)

        btn_layout.addWidget(self.btn_reset)
        btn_layout.addWidget(self.btn_save)
        layout.addLayout(btn_layout)

        layout.addStretch()

    def _load_settings(self) -> dict:
        """Загружает настройки из файла."""
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return self.DEFAULT_SETTINGS.copy()

    def _save_settings(self):
        """Сохраняет настройки в файл."""
        try:
            self.settings = {
                "esn_rate": float(self.edt_esn.text()),
                "overhead_rate": float(self.edt_overhead.text()),
                "profit_rate": float(self.edt_profit.text()),
                "vat_rate": float(self.edt_vat.text()),
                "bank_service_rate": float(self.edt_bank.text()),
                "default_hourly_rate": float(self.edt_hourly_rate.text()),
                "risk_boundary_stages": int(self.edt_risk_stages.text()),
                "risk_boundary_payments": int(self.edt_risk_payments.text()),
            }

            with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)

            QMessageBox.information(
                self, "Сохранено",
                "Настройки успешно сохранены.\n"
                "Они применятся при следующем расчёте бюджетов."
            )
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Неверный формат числа: {e}")

    def _reset_defaults(self):
        """Сбрасывает настройки по умолчанию."""
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Сбросить все настройки к значениям по умолчанию?"
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.settings = self.DEFAULT_SETTINGS.copy()
            self.edt_esn.setText(str(self.settings["esn_rate"]))
            self.edt_overhead.setText(str(self.settings["overhead_rate"]))
            self.edt_profit.setText(str(self.settings["profit_rate"]))
            self.edt_vat.setText(str(self.settings["vat_rate"]))
            self.edt_bank.setText(str(self.settings["bank_service_rate"]))
            self.edt_hourly_rate.setText(str(self.settings["default_hourly_rate"]))
            self.edt_risk_stages.setText(str(self.settings["risk_boundary_stages"]))
            self.edt_risk_payments.setText(str(self.settings["risk_boundary_payments"]))


def get_settings() -> dict:
    """Глобальная функция для получения настроек из любого модуля."""
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return SettingsView.DEFAULT_SETTINGS.copy()