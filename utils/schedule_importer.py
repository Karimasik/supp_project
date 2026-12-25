from datetime import date, datetime
from openpyxl import load_workbook

from models import Task


def normalize_date(value):
    """Преобразует Excel-значение в дату."""

    if value is None:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):

        value = value.strip()

        if not value or value == "—":
            return None

        for fmt in (
            "%d.%m.%Y",
            "%Y-%m-%d",
            "%d/%m/%Y"
        ):
            try:
                return datetime.strptime(
                    value,
                    fmt
                ).date()
            except ValueError:
                continue

    return None


def normalize_text(value):
    if value is None:
        return None

    text = str(value).strip()

    return text or None


def import_schedule(
    file_path,
    db,
    project_id,
    replace=False
):
    """Импортирует график проекта из Excel."""

    workbook = load_workbook(
        file_path,
        data_only=True,
        read_only=True
    )

    if "График" not in workbook.sheetnames:
        raise ValueError(
            "В книге отсутствует лист «График»."
        )

    worksheet = workbook["График"]

    stats = {
        "created": 0,
        "skipped": 0,
        "errors": []
    }

    existing_tasks = (
        db.query(Task)
        .filter(Task.project_id == project_id)
        .all()
    )

    if existing_tasks and not replace:
        raise ValueError(
            "В проекте уже есть задачи. "
            "Импорт отменён во избежание дублирования."
        )

    # Сначала собираем данные в памяти.
    parsed = {}

    for row_number in range(8, worksheet.max_row + 1):

        stage_name = normalize_text(
            worksheet.cell(row_number, 1).value
        )

        node_code = normalize_text(
            worksheet.cell(row_number, 2).value
        )

        level = worksheet.cell(
            row_number,
            3
        ).value

        name = normalize_text(
            worksheet.cell(row_number, 4).value
        )

        phase = normalize_text(
            worksheet.cell(row_number, 5).value
        )

        responsible = normalize_text(
            worksheet.cell(row_number, 6).value
        )

        row_type = normalize_text(
            worksheet.cell(row_number, 8).value
        )

        start = normalize_date(
            worksheet.cell(row_number, 9).value
        )

        end = normalize_date(
            worksheet.cell(row_number, 10).value
        )

        if not node_code or not name:
            stats["skipped"] += 1
            continue

        normalized_type = (
            row_type.lower()
            if row_type
            else ""
        )

        # В зависимости от точных подписей
        # файла может потребоваться уточнение.
        if "прогноз" in normalized_type:
            kind = "forecast"
        elif "факт" in normalized_type:
            kind = "fact"
        elif "план" in normalized_type:
            kind = "planned"
        else:
            stats["errors"].append(
                f"Строка {row_number}: "
                f"неизвестный тип «{row_type}»"
            )
            continue

        if node_code not in parsed:
            parsed[node_code] = {
                "name": name,
                "phase": phase,
                "responsible": responsible,
                "level": level,
                "planned_start": None,
                "planned_end": None,
                "forecast_start": None,
                "forecast_end": None,
                "fact_start": None,
                "fact_end": None,
                "order": len(parsed)
            }

        record = parsed[node_code]

        record[f"{kind}_start"] = start
        record[f"{kind}_end"] = end

    if not parsed:
        raise ValueError(
            "Не найдено ни одной задачи для импорта."
        )

    try:

        if replace:
            # Удаление выполняем только после успешного разбора.
            for old_task in existing_tasks:
                db.delete(old_task)

            db.flush()

        created = {}

        # Сначала создаём все задачи.
        for node_code, item in parsed.items():

            task = Task(
                project_id=project_id,
                node_code=node_code,
                name=item["name"],
                phase=item["phase"],
                sort_order=item["order"],
                planned_start=item["planned_start"],
                planned_end=item["planned_end"],
                forecast_start=item["forecast_start"],
                forecast_end=item["forecast_end"],
                fact_start=item["fact_start"],
                fact_end=item["fact_end"],
                progress=0,
                is_milestone=False
            )

            db.add(task)
            db.flush()

            created[node_code] = task

        # Затем связываем родителей.
        for node_code, task in created.items():

            if "." not in node_code:
                continue

            parent_code = node_code.rsplit(
                ".",
                1
            )[0]

            parent = created.get(parent_code)

            if parent:
                task.parent_id = parent.id
            else:
                stats["errors"].append(
                    f"Не найден родитель "
                    f"{parent_code} для {node_code}"
                )

        db.commit()

        stats["created"] = len(created)

    except Exception:
        db.rollback()
        raise

    finally:
        workbook.close()

    return stats