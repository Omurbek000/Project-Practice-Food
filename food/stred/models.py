from django.db import models
from django.contrib.auth.models import User

class WorkGroup(models.Model):
    name = models.CharField(max_length=150, verbose_name="Название группы")
    members = models.ManyToManyField(User, related_name='work_groups')

    class Meta:
        verbose_name = "Группа"
        verbose_name_plural = "Группы"

    def __str__(self):
        return self.name

class BaseProduct(models.Model):
    """Справочник номенклатуры сырья"""
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='base_products')
    name = models.CharField(max_length=255, verbose_name="Название продукта")
    default_waste_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0, verbose_name="Отход по умолчанию (%)")

    class Meta:
        verbose_name = "Базовый продукт"
        verbose_name_plural = "Справочник продуктов"
        unique_together = ('group', 'name')

    @property
    def latest_cost_per_g(self):
        latest_purchase = self.purchases.order_by('-purchase_date', '-id').first()
        if not latest_purchase: 
            return 0
        return latest_purchase.cost_per_g

    def __str__(self):
        return self.name

class ProductEntry(models.Model):
    """Журнал поставок и закупок"""
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_purchases')
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='group_purchases')
    base_product = models.ForeignKey(BaseProduct, on_delete=models.CASCADE, related_name='purchases')
    total_weight_g = models.DecimalField(max_digits=10, decimal_places=2)
    waste_weight_g = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    purchase_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def usable_weight_g(self):
        return max(self.total_weight_g - self.waste_weight_g, 0)

    @property
    def cost_per_g(self):
        usable = self.usable_weight_g
        if usable <= 0: 
            return 0
        return round(self.total_price / usable, 4)

class Dish(models.Model):
    """Технологические карты блюд"""
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_dishes')
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='group_dishes')
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def total_cost(self):
        return round(sum(ing.cost for ing in self.ingredients.all()), 2)

    @property
    def total_weight_cooked(self):
        return round(sum(ing.weight_cooked_g for ing in self.ingredients.all()), 2)

    @property
    def cost_per_100g(self):
        weight = self.total_weight_cooked
        if weight <= 0: 
            return 0
        return round((self.total_cost / weight) * 100, 2)

    def __str__(self):
        return self.name

class DishIngredient(models.Model):
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE, related_name='ingredients')
    base_product = models.ForeignKey(BaseProduct, on_delete=models.CASCADE)
    weight_raw_g = models.DecimalField(max_digits=10, decimal_places=2)
    cooking_coefficient = models.DecimalField(max_digits=4, decimal_places=2, default=1.0)

    @property
    def weight_cooked_g(self):
        return round(self.weight_raw_g * self.cooking_coefficient, 2)

    @property
    def cost(self):
        return round(self.weight_raw_g * self.base_product.latest_cost_per_g, 2)

class Sale(models.Model):
    """Журнал продаж готовых блюд"""
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='group_sales')
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE, related_name='dish_sales')
    quantity = models.IntegerField(verbose_name="Кол-во порций")
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена продажи за 1 шт")
    sale_date = models.DateField(verbose_name="Дата продажи")

    @property
    def total_revenue(self):
        return round(self.quantity * self.price_per_unit, 2)

    @property
    def total_cogs(self):
        """Фактическая себестоимость проданной партии продуктов"""
        return round(self.quantity * self.dish.total_cost, 2)

class Spoilage(models.Model):
    """Журнал списаний (Порча сырья, брак)"""
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='spoilages')
    base_product = models.ForeignKey(BaseProduct, on_delete=models.CASCADE, verbose_name="Что испортилось")
    weight_g = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Вес списания (г)")
    reason = models.CharField(max_length=255, verbose_name="Причина списания")
    spoilage_date = models.DateField(verbose_name="Дата списания")

    @property
    def lost_money(self):
        return round(self.weight_g * self.base_product.latest_cost_per_g, 2)

class OperatingExpense(models.Model):
    """Постоянные расходы: Аренда, Зарплата, Коммуналка"""
    EXPENSE_TYPES = [
        ('salary', 'Зарплата сотрудникам'),
        ('rent', 'Аренда помещения'),
        ('utilities', 'Коммунальные платежи'),
        ('other', 'Прочие расходы'),
    ]
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='expenses')
    expense_type = models.CharField(max_length=20, choices=EXPENSE_TYPES)
    description = models.CharField(max_length=255, verbose_name="Комментарий")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Сумма (руб)")
    expense_date = models.DateField()

class Employee(models.Model):
    """Справочник сотрудников на точках"""
    POSITION_CHOICES = [
        ('cashier', 'Кассир'),
        ('cook', 'Повар'),
        ('cleaner', 'Уборщик'),
    ]
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='employees', verbose_name="Точка")
    name = models.CharField(max_length=100, verbose_name="Имя")
    position = models.CharField(max_length=20, choices=POSITION_CHOICES, verbose_name="Должность")
    default_daily_rate = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Ставка за смену")

    def __str__(self):
        return f"{self.name} ({self.get_position_display()})"

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"

class EmployeeShift(models.Model):
    """Выход сотрудника на работу"""
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='shifts', verbose_name="Точка")
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, verbose_name="Сотрудник")
    date = models.DateField(verbose_name="Дата смены")
    daily_rate = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Ставка за этот день")
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Премия")
    fine = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Штраф")

    @property
    def total_payout(self):
        return self.daily_rate + self.bonus - self.fine

    def save(self, *args, **kwargs):
        if not self.daily_rate and self.employee:
            self.daily_rate = self.employee.default_daily_rate
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Смена {self.employee.name} ({self.date})"

    class Meta:
        verbose_name = "Рабочая смена сотрудника"
        verbose_name_plural = "Рабочие смены сотрудников"