from PyQt6.QtWidgets import QDateEdit
from PyQt6.QtCore import QDate, Qt


class NullableDateEdit(QDateEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCalendarPopup(True)
        self.setDisplayFormat("dd.MM.yyyy")

        # Минимальная дата - 2000 год (адекватный минимум для проектов)
        self.setMinimumDate(QDate(2000, 1, 1))

        # Специальный текст для пустого значения
        self.setSpecialValueText("— Не задано —")

        # Кнопка очистки
        self.setButtonSymbols(QDateEdit.ButtonSymbols.NoButtons)

    def set_value(self, value):
        if value is None:
            self.setDate(
                self.minimumDate()
            )  # Используем минимум для триггера SpecialValueText
            return
        self.setDate(QDate(value.year, value.month, value.day))

    def value(self):
        current = self.date()
        # Если дата равна минимальной (нашей "пустой"), возвращаем None
        if current == self.minimumDate():
            return None
        return current.toPyDate()

    def focusInEvent(self, event):
        if self.date() == self.minimumDate():
            self.setDate(QDate.currentDate())
        super().focusInEvent(event)