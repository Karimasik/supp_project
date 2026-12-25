from PyQt6.QtWidgets import QDateEdit
from PyQt6.QtCore import QDate


class NullableDateEdit(QDateEdit):
    """Поле даты, которое может быть пустым."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setCalendarPopup(True)
        self.setDisplayFormat("dd.MM.yyyy")

        self._empty_date = QDate(1900, 1, 1)

        self.setMinimumDate(self._empty_date)
        self.setSpecialValueText("—")
        self.setDate(self._empty_date)

    def set_value(self, value):
        """Устанавливает Python-дату или пустое значение."""

        if value is None:
            self.setDate(self._empty_date)
            return

        self.setDate(
            QDate(
                value.year,
                value.month,
                value.day
            )
        )

    def value(self):
        """Возвращает datetime.date или None."""

        current = self.date()

        if current == self._empty_date:
            return None

        return current.toPyDate()

    def clear_value(self):
        """Очищает дату."""
        self.setDate(self._empty_date)