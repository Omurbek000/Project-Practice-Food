from django.contrib import admin
from .models import WorkGroup, ProductEntry

@admin.register(WorkGroup)
class WorkGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    filter_horizontal = ('members',)
    search_fields = ('name',)

@admin.register(ProductEntry)
class ProductEntryAdmin(admin.ModelAdmin):
    list_display = ('product_name', 'purchase_date', 'group', 'total_price', 'real_cost_per_kg')
    list_filter = ('purchase_date', 'group')
    search_fields = ('product_name',)
    readonly_fields = ('created_at',)