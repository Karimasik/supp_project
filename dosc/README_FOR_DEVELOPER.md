# Шпаргалка разработчика СУПП

**Для кого:** Карим Борханов (разработчик и пользователь)  
**Цель:** Понять структуру проекта и уметь вносить изменения

---

## Структура проекта
supp/
1. main.py ← Точка входа, главное окно
2. database.py ← Подключение к SQLite, создание БД
3. models.py ← ВСЕ таблицы базы данных
4. views/ ← Окна и вкладки (UI)\
4.1. catalog_view.py ← Каталог оборудования\
4.2. resources_view.py ← Сотрудники\
4.3. registry_view.py ← Реестр проектов\
4.4. project_detail_view.py ← Детализация проекта (контейнер вкладок)\
4.5. project_passport_tab.py\
4.6. project_equipment_tab.py\
4.7. project_stages_tab.py\
4.8. project_payments_tab.py\
4.9. project_risks_tab.py\
4.10. project_schedule_tab.py\
4.11. project_finance_tab.py\
4.12. project_control_panel_tab.py\
4.13. dashboard_view.py\
4.14. resource_matrix_view.py\
4.15. consolidated_finance_view.py\
4.16. settings_view.py\
5. widgets/\
5.1. gantt_chart.py ← Диаграмма Ганта
6. utils/\
6.1. excel_importer.py ← Парсер Excel\
6.2. excel_exporter.py ← Экспорт в Excel\
6.3. health_calculator.py ← Логика светофора 🟢🟡🔴\
6.4. backup.py ← Автоскрипт бэкапов\
7. assets/\
7.1 app.ico ← Иконка приложения
8. docs/ ← Документация
9. backups/ ← Бэкапы БД
10. portfolio.db ← База данных (НЕ КОММИТИТЬ!)
11. settings.json ← Настройки (НЕ КОММИТИТЬ!)
12. supp.spec ← Конфигурация PyInstaller
13. requirements.txt ← Список библиотек

---

## Как запустить программу для разработки

```bash
# 1. Активируй виртуальное окружение (в PyCharm оно активируется автоматически)
# 2. Запусти:
python main.py
```

## Как внести изменения
## Сценарий 1:
1. Изменить текст на кнопке
2. Найди нужный файл в views/ (например, registry_view.py)
Найди строку с текстом кнопки (например, QPushButton("➕ Новый проект"))
3. Измени текст
4. Сохрани файл (Ctrl + S)
5. Запусти python main.py — увидишь изменения

## Сценарий 2: Добавить новое поле в проект
1. Открой models.py
2. Найди класс Project
3. Добавь новое поле:
```bash
new_field = Column(String(100))
```
4. Сохрани
5. Удали portfolio.db (иначе будет ошибка)
6. Запусти python main.py — БД создастся заново с новым полем
7. Открой нужный view и добавь поле в UI

## Сценарий 3: Изменить формулу расчёта
1. Открой views/project_finance_tab.py
2. Найди метод _recalculate()
3. Измени формулу
4. Сохрани и запусти

## Сценарий 4: Изменить коэффициенты (ЕСН, НДС и т.д.)
НЕ МЕНЯЙ В КОДЕ! Используй модуль «Настройки» в интерфейсе.

## Как пересобрать .exe после изменений

```bash
pyinstaller supp.spec --clean --noconfirm
```
Новый СУПП.exe появится в папке dist/.

## Как работать с Git
После внесения изменений:
```bash
git add .
git commit -m "Описание изменений"
git push
```

Если что-то сломал и хочешь откатиться:

```bash
git checkout .       # Отменить все изменения в файлах
git reset --hard HEAD  # Жёсткий откат к последнему коммиту
```

## Частые ошибки
## Ошибка: ModuleNotFoundError: No module named 'xxx'\
Решение:
```bash
pip install xxx
```
## Ошибка: sqlite3.OperationalError: no such table
Решение: Удали portfolio.db и запусти приложение заново.
## Ошибка: AttributeError: 'Project' object has no attribute 'xxx'
Решение: Ты добавил поле в UI, но забыл добавить его в models.py в класс Project.

## Полезные команды
```bash
# Запустить приложение
python main.py

# Установить библиотеку
pip install pandas

# Обновить все библиотеки
pip install -r requirements.txt --upgrade

# Пересобрать .exe
pyinstaller supp.spec --clean --noconfirm

# Git: посмотреть статус
git status

# Git: посмотреть историю коммитов
git log --oneline
```