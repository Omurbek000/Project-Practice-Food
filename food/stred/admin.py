from django.contrib import admin
from .models import WorkGroup, BaseProduct, ProductEntry, Dish, DishIngredient, Sale, Spoilage, OperatingExpense, Employee, EmployeeShift

@admin.register(WorkGroup)
class WorkGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    filter_horizontal = ('members',)

@admin.register(BaseProduct)
class BaseProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'name', 'default_waste_percent', 'get_cost')
    list_filter = ('group',)

    @admin.display(description='Цена за 1г')
    def get_cost(self, obj):
        return f"{obj.latest_cost_per_g:.4f} руб"

class DishIngredientInline(admin.TabularInline):
    model = DishIngredient
    extra = 1

@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'name', 'total_cost', 'total_weight_cooked', 'cost_per_100g')
    list_filter = ('group',)
    inlines = [DishIngredientInline]

@admin.register(ProductEntry)
class ProductEntryAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'base_product', 'total_weight_g', 'usable_weight_g', 'total_price', 'cost_per_g', 'purchase_date')
    list_filter = ('group', 'purchase_date')

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'name', 'position', 'default_daily_rate')
    list_filter = ('group', 'position')

@admin.register(EmployeeShift)
class EmployeeShiftAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'employee', 'date', 'daily_rate', 'bonus', 'fine', 'total_payout')
    list_filter = ('group', 'date')

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'dish', 'quantity', 'price_per_unit', 'total_revenue', 'total_cogs', 'sale_date')
    list_filter = ('group', 'sale_date')

@admin.register(OperatingExpense)
class OperatingExpenseAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'expense_type', 'amount', 'description', 'expense_date')
    list_filter = ('group', 'expense_type', 'expense_date')

@admin.register(Spoilage)
class SpoilageAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'base_product', 'weight_g', 'lost_money', 'reason', 'spoilage_date')
    list_filter = ('group', 'spoilage_date')