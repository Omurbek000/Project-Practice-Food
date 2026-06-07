from django.db import models
from django.contrib.auth.models import User

class WorkGroup(models.Model):
    """Группа пользователей для совместного просмотра истории кулинарии/закупок"""
    name = models.CharField(max_length=150, verbose_name="Название группы")
    members = models.ManyToManyField(User, related_name='work_groups', verbose_name="Участники")

    class Meta:
        verbose_name = "Группа"
        verbose_name_plural = "Группы"

    def __str__(self):
        return self.name

class ProductEntry(models.Model):
    """Запись о покупке продукта, весе и отходах"""
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='products', verbose_name="Автор записи")
    group = models.ForeignKey(WorkGroup, on_delete=models.CASCADE, related_name='products', verbose_name="Группа")
    product_name = models.CharField(max_length=255, verbose_name="Название продукта")
    
    total_weight_g = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Вес при покупке (грамм)")
    waste_weight_g = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Вес отходов (грамм)")
    total_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Стоимость покупки (руб)")
    
    purchase_date = models.DateField(verbose_name="Дата покупки")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания записи")

    class Meta:
        verbose_name = "Запись о продукте"
        verbose_name_plural = "Записи о продуктах"
        ordering = ['-purchase_date']

    @property
    def usable_weight_g(self):
        """Полезный чистый вес продукта"""
        return max(self.total_weight_g - self.waste_weight_g, 0)

    @property
    def real_cost_per_kg(self):
        """Расчет реальной себестоимости за 1 кг чистого продукта"""
        usable = self.usable_weight_g
        if usable <= 0:
            return 0
        # (Цена / Полезный вес в граммах) * 1000 грамм
        return round((self.total_price / usable) * 1000, 2)

    def __str__(self):
        return f"{self.product_name} ({self.purchase_date})"