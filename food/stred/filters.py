import django_filters
from .models import ProductEntry

class ProductEntryFilter(django_filters.FilterSet):
    # По дням: ?date=2026-06-07
    date = django_filters.DateFilter(field_name='purchase_date')
    
    # По неделям / кастомным периодам: ?start_date=2026-06-01&end_date=2026-06-07
    start_date = django_filters.DateFilter(field_name='purchase_date', lookup_expr='gte')
    end_date = django_filters.DateFilter(field_name='purchase_date', lookup_expr='lte')
    
    # По месяцам: ?month=6
    month = django_filters.NumberFilter(field_name='purchase_date', lookup_expr='month')
    # По годам: ?year=2026
    year = django_filters.NumberFilter(field_name='purchase_date', lookup_expr='year')

    class Meta:
        model = ProductEntry
        fields = ['group', 'product_name', 'date', 'month', 'year']