from django.contrib import admin
from .models import *

@admin.register(WorkGroup)
class WorkGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    filter_horizontal = ('members',)

@admin.register(BaseProduct)
class BaseProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'name', 'default_waste_percent')
    list_filter = ('group',)

@admin.register(ProductEntry)
class ProductEntryAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'base_product', 'total_weight_g', 'total_price', 'purchase_date')
    list_filter = ('group', 'purchase_date')

class DishIngredientInline(admin.TabularInline):
    model = DishIngredient
    extra = 1

@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'name', 'price')
    list_filter = ('group',)
    inlines = [DishIngredientInline]

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'name', 'position', 'default_daily_rate')
    list_filter = ('group', 'position')

@admin.register(EmployeeShift)
class EmployeeShiftAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'employee', 'date', 'daily_rate', 'total_payout')
    list_filter = ('group', 'date')

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'dish', 'quantity', 'total_revenue', 'sale_date')
    list_filter = ('group', 'sale_date')

@admin.register(OperatingExpense)
class OperatingExpenseAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'title', 'amount', 'expense_date')
    list_filter = ('group', 'expense_date')

@admin.register(Spoilage)
class SpoilageAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'base_product', 'quantity_g', 'lost_value', 'reason', 'spoilage_date')
    list_filter = ('group', 'spoilage_date')