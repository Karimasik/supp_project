# utils/backup.py
import os
import shutil
import sqlite3
from datetime import datetime, timedelta
from database import DB_PATH, BASE_DIR

BACKUP_DIR = os.path.join(BASE_DIR, "backups")


def create_backup():
    """Создаёт резервную копию SQLite."""

    if not os.path.exists(DB_PATH):
        return None

    os.makedirs(
        BACKUP_DIR,
        exist_ok=True
    )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_name = (f"portfolio_{timestamp}.db")
    backup_path = os.path.join(BACKUP_DIR, backup_name)

    try:
        source = sqlite3.connect(DB_PATH)
        destination = sqlite3.connect(
            backup_path
        )
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()
        # Проверяем целостность копии.
        with sqlite3.connect(
            backup_path
        ) as check_connection:
            result = check_connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()
        if not result or result[0] != "ok":
            raise RuntimeError(
                "Проверка резервной копии не пройдена"
            )
        return backup_path
    except Exception:
        if os.path.exists(backup_path):
            os.remove(backup_path)
        raise


def cleanup_old_backups(days_to_keep=30):
    """Удаляет старые бэкапы (старше N дней)."""
    if not os.path.exists(BACKUP_DIR):
        return

    boundary = (datetime.now() - timedelta(days=days_to_keep)).timestamp()

    for filename in os.listdir(BACKUP_DIR):
        if not (
                filename.startswith("portfolio_")
                and filename.endswith(".db")
        ):
            continue
        file_path = os.path.join(BACKUP_DIR, filename)
        if os.path.getmtime(file_path) < boundary:
            os.remove(file_path)