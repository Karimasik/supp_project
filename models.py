# models.py
from sqlalchemy import Column, \
    Integer, \
    String, \
    Float, \
    Date, \
    Boolean, \
    ForeignKey, \
    Text, \
    Enum as SAEnum
from sqlalchemy.orm import relationship
from database import Base
import enum


# ===== СПРАВОЧНИКИ =====

class Resource(Base):
    """Сотрудники (ГИП, инженеры, сметчики)."""
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True)
    full_name = Column(String(150), nullable=False, unique=True)
    role = Column(String(50))  # ГИП, Инженер, Сметчик, Начальник ОМТС
    hourly_rate = Column(Float, default=0.0)  # Часовая ставка для расчёта труда

    tasks = relationship("Task", back_populates="assignee")


class EquipmentCatalog(Base):
    """Каталог оборудования (из Калькуляции). Иерархия через parent_id."""
    __tablename__ = "equipment_catalog"

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)  # Корпус цилиндра, Диафрагма 1...
    category = Column(String(100))  # Корпус, Ротор, Внутренний корпус...
    unit = Column(String(20), default="шт")
    price = Column(Float, default=0.0)  # Цена из каталога
    supplier = Column(String(200))
    description = Text()

    # Поля из Калькуляции (для детального расчёта)
    weight_kg = Column(Float, default=0.0)  # Вес заготовки
    material_cost_per_kg = Column(Float, default=0.0)  # Цена материала за кг
    labor_hours = Column(Float, default=0.0)  # Нормочасы
    subcontract_cost = Column(Float, default=0.0)  # Субподряд
    purchased_cost = Column(Float, default=0.0)  # Покупные изделия

    # Иерархия: parent_id → родительский узел (для дерева в UI)
    parent_id = Column(Integer, ForeignKey("equipment_catalog.id"), nullable=True)
    children = relationship("EquipmentCatalog", backref="parent", remote_side=[id])

    # Связь со спецификациями проектов
    project_items = relationship("ProjectEquipment", back_populates="catalog_item")


# ===== ПРОЕКТЫ =====

class ProjectStatus(str, enum.Enum):
    ACTIVE = "В работе"
    ON_HOLD = "Приостановлен"
    COMPLETED = "Завершён"
    ARCHIVED = "Архив"


class ProjectHealth(str, enum.Enum):
    GREEN = "🟢"
    YELLOW = "🟡"
    RED = "🔴"

class ProjectType(str, enum.Enum):
    BIG_PROJECTS = "Крупные проекты"
    SMALL_PROJECTS = "Мелкие/Средние проекты"
    REENGINEERING = "Реинжиниринг"
    CALCULATION = "Расчёт"
    DOCUMENTATION = "Разработка РКД"
    OTHER = "Прочее"

class Project(Base):
    """Реестр проектов (из Паспорта)."""
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True)  # Шифр проекта
    name = Column(String(200), nullable=False)  # Наименование проекта
    customer = Column(String(200))  # Контрагент
    end_customer = Column(String(200))  # Конечный заказчик
    gip = Column(String(200))  # Руководитель проекта
    contract_sum = Column(Float, default=0.0)  # Договорная сумма
    status = Column(SAEnum(ProjectStatus), default=ProjectStatus.ACTIVE)
    health = Column(SAEnum(ProjectHealth), default=ProjectHealth.GREEN)
    start_date = Column(Date)
    end_date = Column(Date)
    description = Text()
    project_type = Column(String(100), nullable=True, default=ProjectType.OTHER.value)

    # Связи
    equipment = relationship("ProjectEquipment", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    budget_items = relationship("BudgetItem", back_populates="project", cascade="all, delete-orphan")
    milestones = relationship("Milestone", back_populates="project", cascade="all, delete-orphan")
    stages = relationship("ProjectStage", back_populates="project", cascade="all, delete-orphan")
    payments = relationship("ProjectPayment", back_populates="project", cascade="all, delete-orphan")
    risks = relationship("ProjectRisk", back_populates="project", cascade="all, delete-orphan")
    documents = relationship("ProjectDocument", back_populates="project", cascade="all, delete-orphan")
    schedule_rows = relationship( "ScheduleRow", back_populates="project", cascade="all, delete-orphan")

    @property
    def total_received(self):
        """Всего получено по платежам."""
        return sum(p.received for p in self.payments)

    @property
    def total_remaining(self):
        """Остаток к получению по всем платежам."""
        return sum(p.remaining for p in self.payments)

    @property
    def health_color(self):
        """Общий статус проекта = худший из этапов и платежей."""
        from utils.health_calculator import calculate_project_health
        return calculate_project_health(self)

    @property
    def equipment_total(self):
        """Стоимость конечных позиций спецификации."""

        return sum(
            item.total_price
                for item in self.equipment
                if not item.children
        )


class ProjectEquipment(Base):
    """Спецификация проекта — какие позиции из каталога в него входят."""
    __tablename__ = "project_equipment"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    catalog_item_id = Column(
        Integer,
        ForeignKey("equipment_catalog.id"),
        nullable=False
    )
    quantity = Column(Float, default=1.0)
    note = Text()

    parent_id = Column(
        Integer,
        ForeignKey("project_equipment.id"),
        nullable=True
    )

    position_code = Column(
        String(50),
        nullable=True
    )

    custom_name = Column(
        String(200),
        nullable=True
    )

    parent = relationship(
        "ProjectEquipment",
        remote_side=[id],
        back_populates="children"
    )

    children = relationship(
        "ProjectEquipment",
        back_populates="parent"
    )

    project = relationship("Project", back_populates="equipment")
    catalog_item = relationship("EquipmentCatalog", back_populates="project_items")

    @property
    def total_price(self):
        """Рекурсивный расчет полной стоимости: свои затраты + стоимость всех дочерних элементов."""
        # 1. Считаем стоимость дочерних элементов (подузлов и деталей)
        children_cost = (
            sum(child.total_price for child in self.children) if self.children else 0
        )

        # 2. Считаем прямые затраты текущего узла (если это конечная деталь или сборка с доп. работами)
        # Логика: если у узла есть каталожная цена, берем её, иначе суммируем составляющие
        base_price = (self.catalog_item.price if self.catalog_item else 0)

        # Если каталожная цена не задана, считаем по калькуляции (вес * цена материала + нормочасы * ставка + субподряд + покупные)
        # Примечание: ставку лучше брать из настроек или ресурса, здесь упрощенно берем из каталога или 0
        calc_cost = 0
        if not base_price and self.catalog_item:
            ci = self.catalog_item
            # Упрощенная формула: материал + субподряд + покупные. (Нормочасы требуют ставки, можно добавить позже)
            calc_cost = (
                (
                            ci.weight_kg * ci.material_cost_per_kg) + ci.subcontract_cost + ci.purchased_cost
            )

        direct_cost = base_price if base_price > 0 else calc_cost

        return (direct_cost * self.quantity) + children_cost

    @property
    def display_name(self):
        if self.custom_name:
            return self.custom_name

        if self.catalog_item:
            return self.catalog_item.name

        return "Без наименования"


# ===== ГРАФИК И БЮДЖЕТ =====

class Task(Base):
    """Задачи графика (РКД, Закупка, Изготовление, Испытания, Отгрузка)."""
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    phase = Column(String(100))  # Фаза: РКД, Закупка, Изготовление...
    name = Column(String(200), nullable=False)
    assignee_id = Column(Integer, ForeignKey("resources.id"))
    start_date = Column(Date)
    end_date = Column(Date)
    progress = Column(Integer, default=0)  # 0-100%
    is_milestone = Column(Boolean, default=False)  # Признак вехи

    project = relationship("Project", back_populates="tasks")
    assignee = relationship("Resource", back_populates="tasks")

    parent_id = Column(Integer, ForeignKey("tasks.id"), nullable=True)
    stage_id = Column(Integer, ForeignKey("project_stages.id"), nullable=True)
    equipment_id = Column(Integer, ForeignKey("project_equipment.id"), nullable=True)
    node_code = Column(String(50), nullable=True)
    sort_order = Column(Integer, default=0)

    planned_start = Column(Date, nullable=True)
    planned_end = Column(Date, nullable=True)

    forecast_start = Column(Date, nullable=True)
    forecast_end = Column(Date, nullable=True)

    fact_start = Column(Date, nullable=True)
    fact_end = Column(Date, nullable=True)

    parent = relationship("Task", remote_side=[id], back_populates="children")
    children = relationship("Task", back_populates="parent")
    stage = relationship("ProjectStage", foreign_keys=[stage_id])
    equipment_item = relationship("ProjectEquipment", foreign_keys=[equipment_id])

    @property
    def duration_days(self):
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days
        return 0

    @property
    def hierarchy_level(self):
        level = 0
        node = self.parent
        visited = set()

        while node is not None:

            if node.id in visited:
                raise ValueError(
                    "Обнаружен цикл в иерархии задач"
                )

            visited.add(node.id)
            level += 1
            node = node.parent

        return level

    @property
    def deviation_days(self):
        if not self.planned_end:
            return None

        actual_or_forecast = (
            self.fact_end
            or self.forecast_end
        )

        if not actual_or_forecast:
            return None

        return (
                actual_or_forecast
                - self.planned_end
        ).days

    @property
    def effective_start(self):
        return (
                self.fact_start
                or self.forecast_start
                or self.planned_start
        )

    @property
    def effective_end(self):
        return (
                self.fact_end
                or self.forecast_end
                or self.planned_end
        )


class BudgetItem(Base):
    """Прочие затраты проекта (труд, командировки, субподряд, накладные)."""
    __tablename__ = "budget_items"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    category = Column(String(100))  # Труд, Командировки, Субподряд, Накладные
    amount = Column(Float, default=0.0)
    note = Text()

    project = relationship("Project", back_populates="budget_items")


class Milestone(Base):
    """Договорные вехи (M07 БГ, M09 Аванс 30%, M25 Испытания...)."""
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    code = Column(String(20))  # M07, M09, M25, M34, M46...
    name = Column(String(200))
    planned_date = Column(Date)
    fact_date = Column(Date)
    is_blocked = Column(Boolean, default=False)
    note = Text()

    project = relationship("Project", back_populates="milestones")

# ===== ЭТАПЫ, ПЛАТЕЖИ, РИСКИ =====

class ProjectStage(Base):
    """Ключевые этапы проекта (из листа «Этапы» в Паспорте)."""
    __tablename__ = "project_stages"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    priority = Column(Integer)
    name = Column(String(200), nullable=False)
    responsible = Column(String(200))
    influence_percent = Column(Float, default=0.0)
    planned_start = Column(Date)
    planned_end = Column(Date)
    forecast_start = Column(Date)
    forecast_end = Column(Date)
    fact_start = Column(Date)
    fact_end = Column(Date)
    risk_boundary_days = Column(Integer, default=7)
    readiness = Column(Integer, default=0)
    status = Column(String(50))
    blocker = Column(Text)
    next_action = Column(Text)

    project = relationship("Project", back_populates="stages")

    @property
    def deviation_days(self):
        if self.planned_end and self.forecast_end:
            return (self.forecast_end - self.planned_end).days
        return 0

    @property
    def health_color(self):
        from utils.health_calculator import calculate_stage_health
        return calculate_stage_health(self)

    @property
    def related_tasks(self):
        from database import SessionLocal
        # Или используйте relationship с primaryjoin, если Session доступен
        return [task for task in self.project.tasks if
            task.stage_id == self.id]  # Заменить на query.filter

    @property
    def calculated_forecast_end(self):

        dates = [
            task.forecast_end
            for task in self.related_tasks
            if task.forecast_end
        ]

        if not dates:
            return self.forecast_end

        return max(dates)

    @property
    def calculated_fact_end(self):

        tasks = self.related_tasks

        if not tasks:
            return self.fact_end

        # Этап не считаем завершённым,
        # если не все работы имеют факт.
        if not all(task.fact_end for task in tasks):
            return None

        return max(
            task.fact_end
                for task in tasks
        )

class ProjectPayment(Base):
    """Платежи и договорные события (из листа «Платежи»)."""
    __tablename__ = "project_payments"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    payment_id = Column(String(20))
    name = Column(String(200))
    condition = Column(Text)
    amount = Column(Float, default=0.0)
    planned_date = Column(Date)
    forecast_date = Column(Date)
    fact_date = Column(Date)
    received = Column(Float, default=0.0)
    overdue_days = Column(Integer, default=0)
    status = Column(String(50))
    responsible = Column(String(200))
    next_action = Column(Text)

    project = relationship("Project", back_populates="payments")

    @property
    def remaining(self):
        return self.amount - self.received

    @property
    def health_color(self):
        from utils.health_calculator import calculate_payment_health
        return calculate_payment_health(self)


class ProjectRisk(Base):
    """Риски и действия (из листа «Риски и действия»)."""
    __tablename__ = "project_risks"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    priority = Column(Integer)
    risk_type = Column(String(50))
    description = Column(Text)
    scenario = Column(Text)
    probability = Column(String(50))
    impact = Column(String(50))
    mitigation_plan = Column(Text)
    contingency_plan = Column(Text)
    responsible = Column(String(200))
    deadline = Column(Date)
    execution_status = Column(String(50))

    project = relationship("Project", back_populates="risks")

class ProjectDocument(Base):
    __tablename__ = "project_documents"

    DOCUMENT_TYPES = ["Опросный лист", "Инженерный расчёт", "Конструкторская документация",
        "Спецификация", "Протокол испытаний", "Договор", "Переписка", "Прочее"
    ]

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    title = Column(String(250), nullable=False)
    document_type = Column(String(100))
    version = Column(String(50))
    file_path = Column(Text)
    responsible_id = Column(Integer, ForeignKey("resources.id"))
    status = Column(String(100))
    note = Column(Text)
    created_at = Column(Date, nullable=True)
    project = relationship("Project", back_populates="documents")
    responsible = relationship("Resource")

class ScheduleRow(Base):
    """Сырые строки импортированного графика (как в Excel)."""
    __tablename__ = "schedule_rows"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    row_index = Column(Integer, nullable=False)   # порядок строки
    data_json = Column(Text, nullable=False)       # JSON: {"Колонка": "значение", ...}

    project = relationship("Project", back_populates="schedule_rows")