# utils/excel_importer.py
import pandas as pd
import re
import win32com.client as win32
import os
from typing import List, Dict, Optional
from sqlalchemy.orm import Session

from models import EquipmentCatalog

from datetime import datetime, date


def parse_calculation_excel(file_path: str, db: Session) -> Dict:
    """
    Парсит файл 'Калькуляция' и загружает в БД.
    Возвращает статистику: сколько узлов, деталей, материалов импортировано.
    """
    stats = {"nodes": 0, "parts": 0, "materials": 0, "errors": []}

    # Читаем все листы
    xls = pd.ExcelFile(file_path)

    # 1. Импортируем справочник материалов (лист с ценами за кг)
    _import_materials(xls, db, stats)

    # 2. Импортируем сводную таблицу (узлы и детали)
    _import_summary_table(xls, db, stats)

    db.commit()
    return stats


def _import_materials(xls: pd.ExcelFile, db: Session, stats: Dict):
    """Импорт справочника материалов (07Х16Н6, 12Х18Н9Т и т.д.)."""
    try:
        # Ищем лист с материалами (обычно первый или с названием)
        df = pd.read_excel(xls, sheet_name=0, header=None)

        # Паттерн для строк с материалами: "Стоимость материала XXX за килограмм"
        material_pattern = re.compile(
            r"Стоимость\s+(.+?)\s+за\s+(кг|гр)",
            re.IGNORECASE
        )

        for idx, row in df.iterrows():
            cell = str(row.iloc[1]) if pd.notna(row.iloc[1]) else ""
            match = material_pattern.search(cell)
            if match:
                material_name = match.group(1).strip()
                unit = match.group(2).strip()
                # Цена в следующей колонке
                price = 0
                for val in row.iloc[4:]:
                    if pd.notna(val):
                        try:
                            price = float(str(val).replace(",", ".").replace(" ", ""))
                            break
                        except:
                            pass

                # Сохраняем как запись в каталоге (категория "Материал")
                existing = db.query(EquipmentCatalog).filter(
                    EquipmentCatalog.name == material_name,
                    EquipmentCatalog.category == "Материал"
                ).first()

                if not existing:
                    mat = EquipmentCatalog(
                        name=material_name,
                        category="Материал",
                        unit=unit,
                        price=price,
                        description=f"Справочная цена из Калькуляции"
                    )
                    db.add(mat)
                    stats["materials"] += 1
    except Exception as e:
        stats["errors"].append(f"Ошибка импорта материалов: {e}")


def _import_summary_table(xls: pd.ExcelFile, db: Session, stats: Dict):
    """Импорт сводной таблицы (узлы и детали с калькуляцией)."""
    df = pd.read_excel(xls, sheet_name=0, header=None)

    # Паттерн для номеров: "1", "1.1", "1.1.1"
    num_pattern = re.compile(r"^(\d+(?:\.\d+)*)$")

    # Словарь: номер строки -> ID созданной записи (для иерархии)
    created_items: Dict[str, int] = {}

    # Проходим по всем строкам
    for idx, row in df.iterrows():
        # Номер в первой колонке
        num_cell = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
        match = num_pattern.match(num_cell)
        if not match:
            continue

        number = match.group(1)

        # Название во второй колонке
        name = str(row.iloc[1]).strip() if pd.notna(row.iloc[1]) else ""
        if not name or name.lower() in ["итого", "наименование", ""]:
            continue

        # Определяем уровень иерархии
        level = number.count(".") + 1  # "1" -> 1, "1.1" -> 2, "1.1.1" -> 3

        # Родитель
        parent_id = None
        if level > 1:
            # Находим родителя: "1.1" -> "1", "1.1.1" -> "1.1"
            parts = number.split(".")
            parent_num = ".".join(parts[:-1])
            parent_id = created_items.get(parent_num)

        # Извлекаем данные из колонок (примерные индексы, могут потребовать корректировки)
        weight = _safe_float(row.iloc[2] if len(row) > 2 else None)  # Вес заготовки
        material_cost = _safe_float(row.iloc[3] if len(row) > 3 else None)  # Материал руб
        labor_hours = _safe_float(row.iloc[4] if len(row) > 4 else None)  # Нормочасы
        salary = _safe_float(row.iloc[5] if len(row) > 5 else None)  # Зарплата
        subcontract = _safe_float(row.iloc[6] if len(row) > 6 else None)  # Субподряд
        purchased = _safe_float(row.iloc[7] if len(row) > 7 else None)

        # Определяем категорию
        if level == 1:
            category = "Узел"
            stats["nodes"] += 1
        else:
            category = "Деталь"
            stats["parts"] += 1

        # Проверяем, не существует ли уже
        existing = db.query(EquipmentCatalog).filter(
            EquipmentCatalog.name == name,
            EquipmentCatalog.parent_id == parent_id
        ).first()

        if existing:
            # Обновляем данные
            existing.weight_kg = weight
            existing.material_cost_per_kg = material_cost
            existing.labor_hours = labor_hours
            existing.subcontract_cost = subcontract
            existing.purchased_cost = purchased
            created_items[number] = existing.id
        else:
            # Создаём новую запись
            new_item = EquipmentCatalog(
                name=name,
                category=category,
                parent_id=parent_id,
                weight_kg=weight,
                material_cost_per_kg=material_cost,
                labor_hours=labor_hours,
                subcontract_cost=subcontract,
                purchased_cost=purchased
            )
            db.add(new_item)
            db.flush()  # Получаем ID до коммита
            created_items[number] = new_item.id


def _safe_float(value) -> float:
    """Безопасно преобразует значение в float."""
    if value is None or pd.isna(value):
        return 0.0
    try:
        s = str(value).replace(",", ".").replace(" ", "").replace("₽", "")
        return float(s)
    except:
        return 0.0


def import_from_file(file_path: str, db: Session) -> Dict:
    """Обёртка для вызова из UI."""
    return parse_calculation_excel(file_path, db)


# utils/excel_importer.py — ДОБАВИТЬ В КОНЕЦ ФАЙЛА

def import_registry_from_excel(file_path: str, db: Session) -> Dict:
    """Импорт реестра проектов из Excel."""
    from models import Project, ProjectStatus

    stats = {"projects": 0, "errors": []}

    try:
        df = pd.read_excel(file_path, sheet_name=0)

        for idx, row in df.iterrows():
            try:
                code = str(row.get('Шифр', '')).strip()
                name = str(row.get('Название', '')).strip()

                if not name:
                    continue

                # Проверяем, существует ли уже
                existing = db.query(Project).filter(Project.code == code).first()
                if existing:
                    continue

                # Определяем статус
                status_str = str(row.get('Статус', 'В работе')).strip()
                try:
                    status = ProjectStatus(status_str)
                except:
                    status = ProjectStatus.ACTIVE

                # Парсим даты
                start_date = _parse_date(row.get('Дата начала'))
                end_date = _parse_date(row.get('Дата окончания'))

                # Парсим сумму
                contract_sum = _safe_float(row.get('Договорная сумма (₽)'))

                project = Project(
                    code=code if code else None,
                    name=name,
                    customer=str(row.get('Заказчик', '')).strip(),
                    end_customer=str(row.get('Конечный заказчик', '')).strip(),
                    gip=str(row.get('ГИП', '')).strip(),
                    status=status,
                    start_date=start_date,
                    end_date=end_date,
                    contract_sum=contract_sum,
                    description=str(row.get('Описание', '')).strip(),
                )
                db.add(project)
                stats["projects"] += 1
            except Exception as e:
                stats["errors"].append(f"Строка {idx + 1}: {e}")

        db.commit()
    except Exception as e:
        stats["errors"].append(f"Ошибка чтения файла: {e}")

    return stats

def import_excel_with_vba(file_path: str):
    """Открывает Excel, выполняет макросы/пересчет и возвращает данные через pandas."""
    if not os.path.exists(file_path):
        raise FileNotFoundError("Файл не найден")

    # Абсолютный путь обязателен для win32com
    abs_path = os.path.abspath(file_path)

    try:
        # Запускаем невидимый экземпляр Excel
        excel = win32.Dispatch("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False

        # Открываем книгу (это автоматически запускает макросы Auto_Open / Workbook_Open)
        wb = excel.Workbooks.Open(abs_path)

        # Принудительно пересчитываем все формулы и макросы
        wb.Application.CalculateFull()

        # Сохраняем как обычный xlsx без макросов во временный файл для безопасного чтения pandas
        temp_path = abs_path.replace(".xlsm", "_temp.xlsx").replace(
            ".xls",
            "_temp.xlsx"
        )
        wb.SaveAs(temp_path, FileFormat=51)  # 51 = xlsx
        wb.Close(False)
        excel.Quit()

        # Теперь читаем чистые данные через pandas
        import pandas as pd
        df = pd.read_excel(temp_path, sheet_name=0)

        # Удаляем временный файл
        os.remove(temp_path)
        return df

    except Exception as e:
        raise RuntimeError(
            f"Ошибка работы с Excel/VBA: {e}. Убедитесь, что Excel установлен."
        )

def _parse_date(value) -> Optional[date]:
    """Парсит дату из Excel."""
    if value is None or pd.isna(value):
        return None
    try:
        if isinstance(value, pd.Timestamp):
            return value.date()
        if isinstance(value, date):
            return value
        # Пробуем разные форматы
        for fmt in ["%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"]:
            try:
                return datetime.strptime(str(value), fmt).date()
            except:
                continue
    except:
        pass
    return None