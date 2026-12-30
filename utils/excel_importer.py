# utils/excel_importer.py
import os
import re
from datetime import datetime, date
from typing import Dict, Optional

import json

import pandas as pd
from sqlalchemy.orm import Session

from models import EquipmentCatalog, Project, ProjectStatus, Resource, Task

try:
    import win32com.client as win32
    HAS_WIN32 = True
except ImportError:
    win32 = None
    HAS_WIN32 = False


# ──────────────────────────────────────────────────────────────────────────
# Вспомогательные функции
# ──────────────────────────────────────────────────────────────────────────

def _safe_float(value) -> float:
    """Безопасно преобразует значение в float."""
    if value is None or pd.isna(value):
        return 0.0
    try:
        s = str(value).replace(",", ".").replace(" ", "").replace("₽", "")
        return float(s)
    except (ValueError, TypeError):
        return 0.0


def _parse_date(value) -> Optional[date]:
    """Парсит дату из Excel."""
    if value is None or pd.isna(value):
        return None
    try:
        if isinstance(value, pd.Timestamp):
            return value.date()
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        text = str(value).strip()
        for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
    except (ValueError, TypeError):
        pass
    return None


def _get_str(row, key: str) -> str:
    """Безопасно достаёт строку из pandas.Series по имени колонки."""
    val = row.get(key)
    if val is None or pd.isna(val):
        return ""
    return str(val).strip()


# ──────────────────────────────────────────────────────────────────────────
# Excel / VBA
# ──────────────────────────────────────────────────────────────────────────

def import_excel_with_vba(file_path: str) -> pd.DataFrame:
    """Открывает .xlsm, выполняет макросы/пересчёт и возвращает данные через pandas."""
    if not os.path.exists(file_path):
        raise FileNotFoundError("Файл не найден")
    if not HAS_WIN32:
        raise RuntimeError("Для чтения .xlsm требуется Windows и пакет pywin32")

    abs_path = os.path.abspath(file_path)
    excel = None
    temp_path = None

    try:
        excel = win32.Dispatch("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False

        wb = excel.Workbooks.Open(abs_path)
        excel.CalculateFull()

        base, _ = os.path.splitext(abs_path)
        temp_path = base + "_temp.xlsx"
        wb.SaveAs(temp_path, FileFormat=51)  # 51 = xlsx
        wb.Close(False)
    except Exception as e:
        raise RuntimeError(
            f"Ошибка работы с Excel/VBA: {e}. Убедитесь, что Excel установлен."
        )
    finally:
        if excel is not None:
            try:
                excel.Quit()
            except Exception:
                pass

    try:
        df = pd.read_excel(temp_path, sheet_name=0)
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
    return df


def _read_excel_any(file_path: str, header=None) -> pd.DataFrame:
    """Читает .xlsm через VBA, остальные — напрямую pandas."""
    if file_path.lower().endswith(".xlsm"):
        return import_excel_with_vba(file_path)
    return pd.read_excel(file_path, sheet_name=0, header=header)


# ──────────────────────────────────────────────────────────────────────────
# Импорт калькуляции (материалы + узлы/детали)
# ──────────────────────────────────────────────────────────────────────────

def parse_calculation_excel(file_path: str, db: Session) -> Dict:
    """Парсит файл 'Калькуляция' и загружает в БД."""
    stats = {"nodes": 0, "parts": 0, "materials": 0, "errors": []}

    try:
        df = _read_excel_any(file_path, header=None)
    except Exception as e:
        stats["errors"].append(f"Ошибка чтения файла: {e}")
        return stats

    try:
        _import_materials(df, db, stats)
        _import_summary_table(df, db, stats)
        db.commit()
    except Exception as e:
        db.rollback()
        stats["errors"].append(f"Ошибка импорта: {e}")

    return stats


def _import_materials(df: pd.DataFrame, db: Session, stats: Dict):
    """Импорт справочника материалов."""
    material_pattern = re.compile(r"Стоимость\s+(.+?)\s+за\s+(кг|гр)", re.IGNORECASE)
    try:
        for _, row in df.iterrows():
            if len(row) < 2 or pd.isna(row.iloc[1]):
                continue
            cell = str(row.iloc[1])
            match = material_pattern.search(cell)
            if not match:
                continue

            material_name = match.group(1).strip()
            unit = match.group(2).strip()

            price = 0.0
            for val in row.iloc[4:]:
                if pd.notna(val):
                    try:
                        price = float(str(val).replace(",", ".").replace(" ", ""))
                        break
                    except (ValueError, TypeError):
                        pass

            existing = (
                db.query(EquipmentCatalog)
                .filter(
                    EquipmentCatalog.name == material_name,
                    EquipmentCatalog.category == "Материал",
                )
                .first()
            )
            if not existing:
                db.add(
                    EquipmentCatalog(
                        name=material_name,
                        category="Материал",
                        unit=unit,
                        price=price,
                        description="Справочная цена из Калькуляции",
                    )
                )
                stats["materials"] += 1
    except Exception as e:
        stats["errors"].append(f"Ошибка импорта материалов: {e}")


def _import_summary_table(df: pd.DataFrame, db: Session, stats: Dict):
    """Импорт сводной таблицы (узлы и детали с иерархией)."""
    num_pattern = re.compile(r"^(\d+(?:\.\d+)*)$")
    created_items: Dict[str, int] = {}

    try:
        for _, row in df.iterrows():
            if len(row) < 2:
                continue

            num_cell = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
            match = num_pattern.match(num_cell)
            if not match:
                continue

            number = match.group(1)
            name = str(row.iloc[1]).strip() if pd.notna(row.iloc[1]) else ""
            if not name or name.lower() in ("итого", "наименование", ""):
                continue

            level = number.count(".") + 1
            parent_id = None
            if level > 1:
                parent_num = ".".join(number.split(".")[:-1])
                parent_id = created_items.get(parent_num)

            weight = _safe_float(row.iloc[2] if len(row) > 2 else None)
            material_cost = _safe_float(row.iloc[3] if len(row) > 3 else None)
            labor_hours = _safe_float(row.iloc[4] if len(row) > 4 else None)
            subcontract = _safe_float(row.iloc[6] if len(row) > 6 else None)
            purchased = _safe_float(row.iloc[7] if len(row) > 7 else None)

            category = "Узел" if level == 1 else "Деталь"

            existing = (
                db.query(EquipmentCatalog)
                .filter(
                    EquipmentCatalog.name == name,
                    EquipmentCatalog.parent_id == parent_id,
                )
                .first()
            )

            if existing:
                existing.weight_kg = weight
                existing.material_cost_per_kg = material_cost
                existing.labor_hours = labor_hours
                existing.subcontract_cost = subcontract
                existing.purchased_cost = purchased
                created_items[number] = existing.id
            else:
                new_item = EquipmentCatalog(
                    name=name,
                    category=category,
                    parent_id=parent_id,
                    weight_kg=weight,
                    material_cost_per_kg=material_cost,
                    labor_hours=labor_hours,
                    subcontract_cost=subcontract,
                    purchased_cost=purchased,
                )
                db.add(new_item)
                db.flush()
                created_items[number] = new_item.id
                if category == "Узел":
                    stats["nodes"] += 1
                else:
                    stats["parts"] += 1
    except Exception as e:
        stats["errors"].append(f"Ошибка импорта сводной таблицы: {e}")


def import_from_file(file_path: str, db: Session) -> Dict:
    """Обёртка для вызова из UI (импорт калькуляции)."""
    return parse_calculation_excel(file_path, db)


# ──────────────────────────────────────────────────────────────────────────
# Импорт реестра проектов
# ──────────────────────────────────────────────────────────────────────────

def import_registry_from_excel(file_path: str, db: Session) -> Dict:
    """Импорт реестра проектов из Excel."""
    stats = {"projects": 0, "errors": []}

    try:
        df = pd.read_excel(file_path, sheet_name=0)
    except Exception as e:
        stats["errors"].append(f"Ошибка чтения файла: {e}")
        return stats

    try:
        for idx, row in df.iterrows():
            try:
                code = _get_str(row, "Шифр")
                name = _get_str(row, "Название")
                if not name:
                    continue

                existing = (
                    db.query(Project)
                    .filter(Project.code == code if code else Project.code.is_(None))
                    .first()
                )
                if existing:
                    continue

                status_str = _get_str(row, "Статус") or "В работе"
                try:
                    status = ProjectStatus(status_str)
                except Exception:
                    status = ProjectStatus.ACTIVE

                project = Project(
                    code=code or None,
                    name=name,
                    customer=_get_str(row, "Заказчик"),
                    end_customer=_get_str(row, "Конечный заказчик"),
                    gip=_get_str(row, "ГИП"),
                    status=status,
                    start_date=_parse_date(row.get("Дата начала")),
                    end_date=_parse_date(row.get("Дата окончания")),
                    contract_sum=_safe_float(row.get("Договорная сумма (₽)")),
                    description=_get_str(row, "Описание"),
                )
                db.add(project)
                stats["projects"] += 1
            except Exception as e:
                stats["errors"].append(f"Строка {idx + 1}: {e}")

        db.commit()
    except Exception as e:
        db.rollback()
        stats["errors"].append(f"Ошибка импорта: {e}")

    return stats


# ──────────────────────────────────────────────────────────────────────────
# Импорт графика проекта
# ──────────────────────────────────────────────────────────────────────────

def _norm_header(s) -> str:
    return (
        str(s)
        .replace("\u00a0", " ")
        .replace("\n", " ")
        .replace("\r", " ")
        .strip()
        .lower()
    )

def import_schedule_from_excel(
    file_path: str, project_id: int, db: Session
) -> Dict:
    """Импорт графика: создаёт Task с датами для Ганта.
    Заголовки ищутся в первых 20 строках (на случай объединённых ячеек/шапки).
    """
    from models import Resource

    stats = {"tasks": 0, "errors": []}

    try:
        df_raw = pd.read_excel(file_path, sheet_name=0, header=None)
    except Exception as e:
        stats["errors"].append(f"Ошибка чтения файла: {e}")
        return stats

    # Ищем строку с заголовками
    header_row = None
    for i in range(min(20, len(df_raw))):
        vals = [_norm_header(v) for v in df_raw.iloc[i].values if pd.notna(v)]
        if any("наименован" in v for v in vals):
            header_row = i
            break

    if header_row is None:
        stats["errors"].append(
            "Не найдена строка с заголовком 'Наименование'. "
            "Проверьте файл: заголовки должны быть в первых 20 строках."
        )
        return stats

    headers = [
        str(v).strip() if pd.notna(v) else f"col_{idx}"
        for idx, v in enumerate(df_raw.iloc[header_row].values)
    ]
    df = df_raw.iloc[header_row + 1:].copy()
    df.columns = headers
    df = df.reset_index(drop=True)

    cols = {_norm_header(c): c for c in df.columns}

    def _find(*keywords):
        for k, c in cols.items():
            if any(kw in k for kw in keywords):
                return c
        return None

    col_code = _find("№ узла", "узел", "шифр", "код")
    col_name = _find("наименование")
    col_phase = _find("этап работ", "этап", "фаза", "стадия")
    col_assignee = _find("ответственный")
    col_rowtype = _find("тип строки", "тип")
    col_start = _find("дата начала", "начал")
    col_end = _find("дата окончания", "окончан")
    col_status = _find("статус")

    if not col_name:
        stats["errors"].append(
            f"Не найдена колонка 'Наименование'. "
            f"Доступные колонки: {list(df.columns)}"
        )
        return stats

    tasks_by_code = {}

    def get_or_create_resource(full_name: str):
        if not full_name:
            return None
        res = db.query(Resource).filter(Resource.full_name == full_name).first()
        if res is None:
            res = Resource(full_name=full_name, role="")
            db.add(res)
            db.flush()
        return res

    try:
        for _, row in df.iterrows():
            name_val = row.get(col_name)
            if name_val is None or pd.isna(name_val):
                continue
            name = str(name_val).strip()
            if not name or name.lower() in ("итого", "наименование", "всего", ""):
                continue

            code = _get_str(row, col_code) if col_code else ""
            row_type = (_get_str(row, col_rowtype) if col_rowtype else "").lower()
            is_fact = row_type.startswith("факт")

            start = _parse_date(row.get(col_start)) if col_start else None
            end = _parse_date(row.get(col_end)) if col_end else None

            status_str = (_get_str(row, col_status) if col_status else "").lower()
            if "заверш" in status_str or "выполн" in status_str:
                progress = 100
            elif "работе" in status_str or "выполня" in status_str:
                progress = 50
            else:
                progress = 0

            phase = _get_str(row, col_phase) if col_phase else ""
            assignee_name = _get_str(row, col_assignee) if col_assignee else ""

            key = code or name

            if key in tasks_by_code:
                task = tasks_by_code[key]
                if is_fact:
                    task.fact_start = start
                    task.fact_end = end
                else:
                    task.planned_start = start
                    task.planned_end = end
                    if not task.start_date:
                        task.start_date = start
                    if not task.end_date:
                        task.end_date = end
                if progress > (task.progress or 0):
                    task.progress = progress
                continue

            task = Task(
                project_id=project_id,
                name=name,
                phase=phase or None,
                node_code=code or None,
                planned_start=None if is_fact else start,
                planned_end=None if is_fact else end,
                start_date=None if is_fact else start,
                end_date=None if is_fact else end,
                fact_start=start if is_fact else None,
                fact_end=end if is_fact else None,
                progress=progress,
                is_milestone=False,
            )

            if assignee_name:
                res = get_or_create_resource(assignee_name)
                if res:
                    task.assignee_id = res.id

            db.add(task)
            db.flush()
            tasks_by_code[key] = task
            stats["tasks"] += 1

        db.commit()
    except Exception as e:
        db.rollback()
        stats["errors"].append(str(e))

    return stats
import json


def import_schedule_rows(file_path: str, project_id: int, db: Session) -> Dict:
    """Импорт графика как есть: сохраняет строки Excel в ScheduleRow."""
    from models import ScheduleRow

    stats = {"rows": 0, "headers": [], "errors": []}

    try:
        df_raw = pd.read_excel(file_path, sheet_name=0, header=None)
    except Exception as e:
        stats["errors"].append(f"Ошибка чтения файла: {e}")
        return stats

    # Ищем строку заголовков: где есть хотя бы одно из ключевых слов
    header_row = None
    for i in range(min(20, len(df_raw))):
        vals = [_norm_header(v) for v in df_raw.iloc[i].values if pd.notna(v)]
        if any(
            kw in v
            for v in vals
            for kw in ("наименован", "задач", "дата", "начал", "окончан")
        ):
            header_row = i
            break

    if header_row is None:
        stats["errors"].append(
            "Не найдена строка с заголовками. "
            "Проверьте файл: заголовки должны быть в первых 20 строках."
        )
        return stats

    headers = [
        str(v).strip() if pd.notna(v) else f"col_{idx}"
        for idx, v in enumerate(df_raw.iloc[header_row].values)
    ]
    df = df_raw.iloc[header_row + 1:].copy()
    df.columns = headers
    df = df.reset_index(drop=True)

    stats["headers"] = headers

    try:
        db.query(ScheduleRow).filter(
            ScheduleRow.project_id == project_id
        ).delete()

        for idx, (_, row) in enumerate(df.iterrows()):
            values = [row.get(c) for c in df.columns]
            if all(v is None or pd.isna(v) for v in values):
                continue

            data = {}
            for c in df.columns:
                v = row.get(c)
                if v is None or pd.isna(v):
                    data[str(c)] = None
                elif isinstance(v, (pd.Timestamp, datetime, date)):
                    data[str(c)] = v.strftime("%d.%m.%Y")
                else:
                    data[str(c)] = str(v)

            db.add(ScheduleRow(
                project_id=project_id,
                row_index=idx,
                data_json=json.dumps(data, ensure_ascii=False),
            ))
            stats["rows"] += 1

        db.commit()
    except Exception as e:
        db.rollback()
        stats["errors"].append(f"Ошибка сохранения: {e}")

    return stats


def load_schedule_rows(project_id: int, db: Session):
    """Возвращает (headers, rows) из ScheduleRow для отображения."""
    from models import ScheduleRow

    items = (
        db.query(ScheduleRow)
        .filter(ScheduleRow.project_id == project_id)
        .order_by(ScheduleRow.row_index)
        .all()
    )
    if not items:
        return [], []

    headers = []
    rows = []
    for item in items:
        data = json.loads(item.data_json)
        if not headers:
            headers = list(data.keys())
        rows.append([data.get(h) for h in headers])
    return headers, rows