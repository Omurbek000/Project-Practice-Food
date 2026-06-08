from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal
from django.core.validators import MinValueValidator

class WorkGroup(models.Model):
    name = models.CharField(max_length=150, verbose_name="Название группы")
    members = models.ManyToManyField(User, related_name='work_groups', verbose_name="Участники")

    class Meta:
        verbose_name = "Группа"
        verbose_name_plural = "Группы"
        indexes = [models.Index(fields=['name'])]

    def __str__(self):
        return self.name

class BaseProduct(models.Model):
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='base_products')
    name = models.CharField(max_length=255, verbose_name="Название продукта")
    default_waste_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0, verbose_name="Отход (%)", validators=[MinValueValidator(0)])

    class Meta:
        verbose_name = "Базовый продукт"
        verbose_name_plural = "Справочник продуктов"
        unique_together = ('group', 'name')
        indexes = [models.Index(fields=['group', 'name'])]

    @property
    def latest_cost_per_g(self):
        latest_purchase = self.purchases.order_by('-purchase_date', '-id').first()
        if not latest_purchase:
            return Decimal('0.0000')
        return latest_purchase.cost_per_g

    def __str__(self):
        return f"{self.name} ({self.group.name})"

class ProductEntry(models.Model):
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='product_entries')
    base_product = models.ForeignKey(BaseProduct, on_delete=models.CASCADE, related_name='purchases')
    total_weight_g = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    waste_weight_g = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, validators=[MinValueValidator(0)])
    usable_weight_g = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    cost_per_g = models.DecimalField(max_digits=10, decimal_places=6, blank=True, null=True)
    purchase_date = models.DateField(db_index=True)
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        indexes = [models.Index(fields=['group', 'purchase_date'])]

    def save(self, *args, **kwargs):
        if self.waste_weight_g is None:
            pct = self.base_product.default_waste_percent / Decimal('100.0')
            self.waste_weight_g = self.total_weight_g * pct
        self.usable_weight_g = self.total_weight_g - self.waste_weight_g
        if self.usable_weight_g > 0:
            self.cost_per_g = self.total_price / self.usable_weight_g
        else:
            self.cost_per_g = Decimal('0.0000')
        super().save(*args, **kwargs)

class Dish(models.Model):
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='dishes')
    name = models.CharField(max_length=255, db_index=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, validators=[MinValueValidator(0)])
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        indexes = [models.Index(fields=['group', 'name'])]

    @property
    def total_cost(self):
        return sum(ing.cost for ing in self.ingredients.select_related('base_product'))

    @property
    def total_weight_cooked(self):
        return sum(ing.weight_cooked_g for ing in self.ingredients.all())

    @property
    def cost_per_100g(self):
        w = self.total_weight_cooked
        if w > 0:
            return (self.total_cost / w) * Decimal('100.0')
        return Decimal('0.00')

class DishIngredient(models.Model):
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE, related_name='ingredients')
    base_product = models.ForeignKey(BaseProduct, on_delete=models.CASCADE)
    weight_raw_g = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    weight_cooked_g = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    @property
    def cost(self):
        return self.weight_raw_g * self.base_product.latest_cost_per_g

class Sale(models.Model):
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='sales')
    dish = models.ForeignKey(Dish, on_delete=models.CASCADE)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    sale_date = models.DateField(db_index=True)

    @property
    def total_revenue(self):
        return self.quantity * self.price_per_unit

    @property
    def total_cogs(self):
        return self.quantity * self.dish.total_cost

    class Meta:
        indexes = [models.Index(fields=['group', 'sale_date'])]

class OperatingExpense(models.Model):
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    expense_date = models.DateField(db_index=True)

    class Meta:
        indexes = [models.Index(fields=['group', 'expense_date'])]

class Spoilage(models.Model):
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE)
    base_product = models.ForeignKey(BaseProduct, on_delete=models.CASCADE)
    quantity_g = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    reason = models.CharField(max_length=255)
    spoilage_date = models.DateField(db_index=True)

    @property
    def lost_value(self):
        return self.quantity_g * self.base_product.latest_cost_per_g

    class Meta:
        indexes = [models.Index(fields=['group', 'spoilage_date'])]

class Employee(models.Model):
    POSITION_CHOICES = [
        ('cashier', 'Кассир'),
        ('admin', 'Администратор'),
        ('cook', 'Повар'),
        ('cleaner', 'Уборщица'),
        ('trainee', 'Стажёр'),
        ('manager', 'Управляющий'),
    ]
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE)
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='employee_profile')
    name = models.CharField(max_length=255)
    position = models.CharField(max_length=50, choices=POSITION_CHOICES)
    default_daily_rate = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    class Meta:
        indexes = [models.Index(fields=['group'])]

class EmployeeShift(models.Model):
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE)
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    date = models.DateField(db_index=True)
    daily_rate = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    fine = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])

    @property
    def total_payout(self):
        return self.daily_rate + self.bonus - self.fine

    class Meta:
        indexes = [models.Index(fields=['group', 'date'])]