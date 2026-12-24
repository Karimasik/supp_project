# utils/backup.py
import os
import shutil
from datetime import date
from database import DB_PATH, BASE_DIR

BACKUP_DIR = os.path.join(BASE_DIR, "backups")


def create_backup():
    """Создаёт резервную копию БД."""
    if not os.path.exists(DB_PATH):
        return None

    # Создаём папку backups, если её нет
    os.makedirs(BACKUP_DIR, exist_ok=True)

    # Имя файла с датой
    backup_name = f"portfolio_{date.today().strftime('%Y%m%d')}.db"
    backup_path = os.path.join(BACKUP_DIR, backup_name)

    # Копируем файл
    try:
        shutil.copy2(DB_PATH, backup_path)
        return backup_path
    except Exception as e:
        print(f"Ошибка создания бэкапа: {e}")
        return None


def cleanup_old_backups(days_to_keep=30):
    """Удаляет старые бэкапы (старше N дней)."""
    if not os.path.exists(BACKUP_DIR):
        return

    today = date.today()
    for filename in os.listdir(BACKUP_DIR):
        if not filename.startswith("portfolio_") or not filename.endswith(".db"):
            continue

        # Извлекаем дату из имени файла
        try:
            date_str = filename.replace("portfolio_", "").replace(".db", "")
            file_date = date(int(date_str[:4]), int(date_str[4:6]), int(date_str[6:8]))
            age_days = (today - file_date).days

            if age_days > days_to_keep:
                os.remove(os.path.join(BACKUP_DIR, filename))
        except:
            continue