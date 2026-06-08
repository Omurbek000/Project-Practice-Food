from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WorkGroupViewSet, BaseProductViewSet, ProductEntryViewSet,
    DishViewSet, SaleViewSet, SpoilageViewSet, OperatingExpenseViewSet,
    EmployeeViewSet, EmployeeShiftViewSet, DailyFinanceReportView, UserMeView,
    UsersListView, AddGroupMemberView
)

router = DefaultRouter()
router.register(r'groups', WorkGroupViewSet)
router.register(r'products', BaseProductViewSet)
router.register(r'entries', ProductEntryViewSet)
router.register(r'dishes', DishViewSet)
router.register(r'employees', EmployeeViewSet)
router.register(r'shifts', EmployeeShiftViewSet)
router.register(r'sales', SaleViewSet)
router.register(r'expenses', OperatingExpenseViewSet)
router.register(r'spoilages', SpoilageViewSet)

urlpatterns = [
    path('v1/', include(router.urls)),
    path('v1/me/', UserMeView.as_view(), name='user-me'),
    path('v1/users/', UsersListView.as_view(), name='users-list'),
    path('v1/reports/daily/', DailyFinanceReportView.as_view(), name='daily-report'),
    path('v1/groups/<int:group_id>/add_member/', AddGroupMemberView.as_view(), name='add-group-member'),
]