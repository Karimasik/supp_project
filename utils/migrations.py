import sqlite3
from datetime import datetime
from pathlib import Path


def get_columns(connection, table_name):
    """Возвращает перечень столбцов таблицы."""

    cursor = connection.execute(
        f'PRAGMA table_info("{table_name}")'
    )

    return {
        row[1]
        for row in cursor.fetchall()
    }


def add_column_if_missing(
    connection,
    table_name,
    column_name,
    column_definition
):
    """Добавляет столбец, если его ещё нет."""

    columns = get_columns(
        connection,
        table_name
    )

    if column_name in columns:
        return False

    connection.execute(
        f'ALTER TABLE "{table_name}" '
        f'ADD COLUMN "{column_name}" '
        f'{column_definition}'
    )

    return True


def migrate_database(db_path):
    """Обновляет структуру локальной базы данных."""

    db_path = Path(db_path)

    if not db_path.exists():
        return []

    changes = []

    with sqlite3.connect(db_path) as connection:

        connection.execute("PRAGMA foreign_keys = ON")

        migrations = [
            (
                "projects",
                "project_type",
                "VARCHAR(100)"
            ),
            (
                "projects",
                "contract_number",
                "VARCHAR(100)"
            ),
            (
                "projects",
                "contract_date",
                "DATE"
            ),
            (
                "projects",
                "gip_resource_id",
                "INTEGER REFERENCES resources(id)"
            ),
            (
                "project_equipment",
                "parent_id",
                "INTEGER REFERENCES project_equipment(id)"
            ),
            (
                "project_equipment",
                "position_code",
                "VARCHAR(50)"
            ),
            (
                "project_equipment",
                "custom_name",
                "VARCHAR(200)"
            ),
            (
                "tasks",
                "parent_id",
                "INTEGER REFERENCES tasks(id)"
            ),
            (
                "tasks",
                "stage_id",
                "INTEGER REFERENCES project_stages(id)"
            ),
            (
                "tasks",
                "equipment_id",
                "INTEGER REFERENCES project_equipment(id)"
            ),
            (
                "tasks",
                "node_code",
                "VARCHAR(50)"
            ),
            (
                "tasks",
                "sort_order",
                "INTEGER DEFAULT 0"
            ),
            (
                "tasks",
                "planned_start",
                "DATE"
            ),
            (
                "tasks",
                "planned_end",
                "DATE"
            ),
            (
                "tasks",
                "forecast_start",
                "DATE"
            ),
            (
                "tasks",
                "forecast_end",
                "DATE"
            ),
            (
                "tasks",
                "fact_start",
                "DATE"
            ),
            (
                "tasks",
                "fact_end",
                "DATE"
            ),
            (
                "project_payments",
                "responsible_id",
                "INTEGER REFERENCES resources(id)"
            ),
            (
                "project_stages",
                "responsible_id",
                "INTEGER REFERENCES resources(id)"
            ),
            (
                "project_risks",
                "responsible_id",
                "INTEGER REFERENCES resources(id)"
            ),
        ]

        for table, column, definition in migrations:

            if add_column_if_missing(
                connection,
                table,
                column,
                definition
            ):
                changes.append(
                    f"{table}.{column}"
                )

        connection.execute("""
            UPDATE projects
            SET project_type = 'Прочее'
            WHERE project_type IS NULL
        """)

        # Сохраняем старые даты задач как плановые.
        # Выполняется только для записей без новых дат.
        connection.execute("""
            UPDATE tasks
            SET planned_start = start_date
            WHERE planned_start IS NULL
              AND start_date IS NOT NULL
        """)

        connection.execute("""
            UPDATE tasks
            SET planned_end = end_date
            WHERE planned_end IS NULL
              AND end_date IS NOT NULL
        """)

        connection.commit()

    return changes