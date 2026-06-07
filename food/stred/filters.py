import django_filters
from .models import ProductEntry

class ProductEntryFilter(django_filters.FilterSet):
    # Поиск по имени базового продукта (частичное совпадение без учета регистра)
    product_name = django_filters.CharFilter(field_name='base_product__name', lookup_expr='icontains')
    
    # Фильтры по датам
    date = django_filters.DateFilter(field_name='purchase_date')
    start_date = django_filters.DateFilter(field_name='purchase_date', lookup_expr='gte')
    end_date = django_filters.DateFilter(field_name='purchase_date', lookup_expr='lte')
    
    # По месяцам и годам
    month = django_filters.NumberFilter(field_name='purchase_date', lookup_expr='month')
    year = django_filters.NumberFilter(field_name='purchase_date', lookup_expr='year')

    class Meta:
        model = ProductEntry
        fields = ['group']  # Модель валидирует только прямые поля