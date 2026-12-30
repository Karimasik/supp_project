# database.py
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base
import os
from pathlib import Path
from utils.migrations import migrate_database

# ── Пути ────────────────────────────────────────────────────────────────
# BASE_DIR — папка, где лежит этот файл (корень проекта).
# Нужен для импорта в settings_view.py и других модулях.
BASE_DIR = Path(__file__).resolve().parent

# База данных хранится рядом с проектом.
# Если хотите хранить в домашней папке пользователя — раскомментируйте
# альтернативный вариант ниже.
USER_DATA_DIR = BASE_DIR
# USER_DATA_DIR = Path.home() / ".supp_project"

USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = str(USER_DATA_DIR / "portfolio.db")

print(f"💾 База данных находится по пути: {DB_PATH}")

# Создаём движок SQLite. echo=False — не спамить SQL-запросами в консоль
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False, connect_args={"check_same_thread": False})
# Фабрика сессий — через неё будем делать запросы
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
# Базовый класс для всех моделей
Base = declarative_base()

def get_db():
    """Контекстный менеджер для безопасной работы с сессией."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def _ensure_column(table: str, column: str, ddl_type: str):
    """Добавляет столбец в таблицу, если его ещё нет."""
    inspector = inspect(engine)
    if table not in inspector.get_table_names():
        return
    cols = [c["name"] for c in inspector.get_columns(table)]
    if column in cols:
        return
    with engine.connect() as conn:
        conn.execute(text(f'ALTER TABLE {table} ADD COLUMN {column} {ddl_type}'))
        conn.commit()
        print(f"✓ Добавлен столбец {table}.{column}")

def init_db():
    from models import (
        Project, EquipmentCatalog, Task, BudgetItem, Resource,
        ProjectEquipment, Milestone, ProjectStage, ProjectPayment, ProjectRisk, ProjectDocument, ScheduleRow
    )
    """Создать все таблицы, если их ещё нет. Вызывается при старте."""
    # Импортируем ВСЕ модели, чтобы SQLAlchemy зарегистрировал их в Base.metadata
    from models import (
        Project, EquipmentCatalog, Task, BudgetItem, Resource,
        ProjectEquipment, Milestone, ProjectStage, ProjectPayment, ProjectRisk, ProjectDocument
    )
    Base.metadata.create_all(bind=engine)

    changes = migrate_database(DB_PATH)

    if changes:
        print("✓ База данных обновлена:", "," .join(changes))

    print(f"✓ База данных инициализирована и готова к работе")