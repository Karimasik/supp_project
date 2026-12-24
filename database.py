# database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os

# Путь к БД — рядом с main.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "portfolio.db")

# Создаём движок SQLite. echo=False — не спамить SQL-запросами в консоль
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False,
                       connect_args={"check_same_thread": False})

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


def init_db():
    """Создать все таблицы, если их ещё нет. Вызывается при старте."""
    # Импортируем ВСЕ модели, чтобы SQLAlchemy зарегистрировал их в Base.metadata
    from models import (
        Project, EquipmentCatalog, Task, BudgetItem, Resource,
        ProjectEquipment, Milestone, ProjectStage, ProjectPayment, ProjectRisk
    )
    Base.metadata.create_all(bind=engine)
    print(f"✓ База данных инициализирована: {DB_PATH}")