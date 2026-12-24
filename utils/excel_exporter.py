# utils/excel_exporter.py
import pandas as pd
from datetime import date


def export_registry(projects, file_path: str):
    """Экспорт реестра проектов в Excel."""
    data = []
    for p in projects:
        data.append({
            'Шифр': p.code or "",
            'Название': p.name,
            'Заказчик': p.customer or "",
            'Конечный заказчик': p.end_customer or "",
            'ГИП': p.gip or "",
            'Статус': p.status.value if p.status else "",
            'Здоровье': p.health_color.value if p.health_color else "",
            'Дата начала': p.start_date.strftime("%d.%m.%Y") if p.start_date else "",
            'Дата окончания': p.end_date.strftime("%d.%m.%Y") if p.end_date else "",
            'Договорная сумма (₽)': p.contract_sum or 0,
            'Описание': p.description or "",
        })

    df = pd.DataFrame(data)
    df.to_excel(file_path, index=False, sheet_name='Реестр проектов')


def export_project_equipment(project, file_path: str):
    """Экспорт спецификации оборудования проекта в Excel."""
    data = []
    for item in project.equipment:
        data.append({
            'Наименование': item.catalog_item.name if item.catalog_item else "",
            'Категория': item.catalog_item.category if item.catalog_item else "",
            'Количество': item.quantity,
            'Цена за ед. (₽)': item.catalog_item.price if item.catalog_item else 0,
            'Сумма (₽)': item.total_price,
            'Примечание': item.note or "",
        })

    df = pd.DataFrame(data)

    # Добавляем итоговую строку
    total_row = pd.DataFrame([
        {
            'Наименование': 'ИТОГО',
            'Категория': '',
            'Количество': '',
            'Цена за ед. (₽)': '',
            'Сумма (₽)': project.equipment_total,
            'Примечание': '',
        }
    ])
    df = pd.concat([df, total_row], ignore_index=True)

    df.to_excel(file_path, index=False, sheet_name='Спецификация')


def export_project_budget(project, file_path: str):
    """Экспорт бюджета проекта в Excel."""
    data = []

    # Раздел 1: Основное оборудование
    data.append({
        'Категория': 'ОСНОВНОЕ ОБОРУДОВАНИЕ',
        'Сумма (₽)': project.equipment_total,
        'Примечание': ''
    })
    for item in project.equipment:
        data.append({
            'Категория': f"  • {item.catalog_item.name if item.catalog_item else ''}",
            'Сумма (₽)': item.total_price,
            'Примечание': item.note or "",
        })

    # Раздел 2: Прочие затраты
    data.append({'Категория': '', 'Сумма (₽)': '', 'Примечание': ''})
    data.append({'Категория': 'ПРОЧИЕ ЗАТРАТЫ', 'Сумма (₽)': '', 'Примечание': ''})
    for b in project.budget_items:
        data.append({
            'Категория': f"  • {b.category}",
            'Сумма (₽)': b.amount,
            'Примечание': b.note or "",
        })

    # Итого
    total_budget = project.equipment_total + sum(b.amount for b in project.budget_items)
    data.append({'Категория': '', 'Сумма (₽)': '', 'Примечание': ''})
    data.append({
        'Категория': 'ИТОГО БЮДЖЕТ',
        'Сумма (₽)': total_budget,
        'Примечание': ''
    })
    data.append({
        'Категория': 'Договорная сумма',
        'Сумма (₽)': project.contract_sum,
        'Примечание': ''
    })
    data.append({
        'Категория': 'МАРЖА',
        'Сумма (₽)': project.contract_sum - total_budget,
        'Примечание': ''
    })

    df = pd.DataFrame(data)
    df.to_excel(file_path, index=False, sheet_name='Бюджет')


def export_consolidated_finance(data_list, file_path: str):
    """Экспорт консолидированных финансов в Excel."""
    data = []
    for row in data_list:
        data.append({
            'Проект': row['name'],
            'Шифр': row['code'],
            'Заказчик': row['customer'],
            'ГИП': row['gip'],
            'Статус': row['status'],
            'Договор (₽)': row['contract'],
            'Бюджет (₽)': row['budget'],
            'Факт (₽)': row['fact'],
            'Отклонение (₽)': row['deviation'],
            'Отклонение (%)': f"{row['deviation_percent']:.1f}%",
            'Маржа (%)': f"{row['margin_percent']:.1f}%",
        })

    df = pd.DataFrame(data)

    # Добавляем итоговую строку
    total_contract = sum(row['contract'] for row in data_list)
    total_budget = sum(row['budget'] for row in data_list)
    total_fact = sum(row['fact'] for row in data_list)
    total_deviation = sum(row['deviation'] for row in data_list)
    avg_margin = (total_deviation / total_contract * 100) if total_contract > 0 else 0

    total_row = pd.DataFrame([
        {
            'Проект': 'ИТОГО',
            'Шифр': '',
            'Заказчик': '',
            'ГИП': '',
            'Статус': '',
            'Договор (₽)': total_contract,
            'Бюджет (₽)': total_budget,
            'Факт (₽)': total_fact,
            'Отклонение (₽)': total_deviation,
            'Отклонение (%)': '',
            'Маржа (%)': f"{avg_margin:.1f}%",
        }
    ])
    df = pd.concat([df, total_row], ignore_index=True)

    df.to_excel(file_path, index=False, sheet_name='Консолидация')