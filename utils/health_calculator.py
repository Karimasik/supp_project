# utils/health_calculator.py
from datetime import date, timedelta
from models import ProjectHealth, ProjectStage, ProjectPayment, Project


def calculate_stage_health(stage: ProjectStage) -> ProjectHealth:
    """
    Рассчитывает здоровье этапа по логике из Паспорта:
    - 🟢 Зелёный: всё по плану
    - 🟡 Жёлтый: отставание до горизонта риска (7 дней)
    - 🔴 Красный: отставание больше горизонта риска или просрочен
    """
    # Если этап не начат и плановая дата начала уже прошла — красный
    today = date.today()

    if not stage.planned_end:
        return ProjectHealth.GREEN

    # Если есть факт окончания — проверяем, уложился ли в план
    if stage.fact_end:
        if stage.fact_end > stage.planned_end:
            deviation = (stage.fact_end - stage.planned_end).days
            if deviation > stage.risk_boundary_days:
                return ProjectHealth.RED
            elif deviation > 0:
                return ProjectHealth.YELLOW
        return ProjectHealth.GREEN

    # Если этап в работе — смотрим прогноз окончания
    if stage.forecast_end:
        deviation = (stage.forecast_end - stage.planned_end).days
        if deviation > stage.risk_boundary_days:
            return ProjectHealth.RED
        elif deviation > 0:
            return ProjectHealth.YELLOW

    # Если плановая дата окончания уже прошла, а факта нет
    if today > stage.planned_end:
        deviation = (today - stage.planned_end).days
        if deviation > stage.risk_boundary_days:
            return ProjectHealth.RED
        elif deviation > 0:
            return ProjectHealth.YELLOW

    return ProjectHealth.GREEN


def calculate_payment_health(payment: ProjectPayment) -> ProjectHealth:
    """
    Рассчитывает здоровье платежа:
    - 🟢 Оплачен или плановая дата ещё не наступила
    - 🟡 Приближается срок (до 14 дней)
    - 🔴 Просрочен (> 14 дней)
    """
    today = date.today()
    warning_days = 14

    amount = payment.amount or 0
    received = payment.received or 0

    # Нулевая или неизвестная сумма не подтверждает оплату.
    if amount <= 0:
        return ProjectHealth.YELLOW

    # Полностью оплаченный платёж.
    if received >= amount:
        return ProjectHealth.GREEN

    # Нет плановой даты — требуется внимание.
    if not payment.planned_date:
        return ProjectHealth.YELLOW

    days_until = (
            payment.planned_date - today
    ).days

    # Просрочка свыше контрольного горизонта.
    if days_until < -warning_days:
        return ProjectHealth.RED

    # Просрочен или приближается срок.
    if days_until <= warning_days:
        return ProjectHealth.YELLOW

    return ProjectHealth.GREEN


def calculate_project_health(project: Project) -> ProjectHealth:
    """
    Общий статус проекта = худший из всех этапов и платежей.
    Если есть хоть один 🔴 — проект 🔴.
    Если есть хоть один 🟡 — проект 🟡.
    Иначе — 🟢.
    """
    worst = ProjectHealth.GREEN

    # Проверяем этапы
    for stage in project.stages:
        stage_health = calculate_stage_health(stage)
        if stage_health == ProjectHealth.RED:
            return ProjectHealth.RED  # Сразу возвращаем — хуже не бывает
        if stage_health == ProjectHealth.YELLOW:
            worst = ProjectHealth.YELLOW

    # Проверяем платежи
    for payment in project.payments:
        pay_health = calculate_payment_health(payment)
        if pay_health == ProjectHealth.RED:
            return ProjectHealth.RED
        if pay_health == ProjectHealth.YELLOW:
            worst = ProjectHealth.YELLOW

    return worst