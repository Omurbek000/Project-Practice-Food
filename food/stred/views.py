from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from datetime import datetime

from .models import (
    WorkGroup, BaseProduct, ProductEntry, Dish, Sale, 
    Spoilage, OperatingExpense, Employee, EmployeeShift
)
from .serializers import (
    WorkGroupSerializer, BaseProductSerializer, ProductEntrySerializer, 
    DishSerializer, SaleSerializer, SpoilageSerializer, 
    OperatingExpenseSerializer, EmployeeSerializer, EmployeeShiftSerializer
)
from .permissions import IsGroupMember

# Эндпоинт для проверки роли пользователя на фронтенде
class UserMeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "username": request.user.username,
            "is_superuser": request.user.is_superuser
        })


class WorkGroupViewSet(viewsets.ModelViewSet):
    queryset = WorkGroup.objects.all()
    serializer_class = WorkGroupSerializer
    permission_classes = [IsAuthenticated, IsGroupMember]

    def get_queryset(self):
        if self.request.user.is_superuser:
            return self.queryset
        return self.queryset.filter(members=self.request.user)

    def perform_create(self, serializer):
        instance = serializer.save()
        instance.members.add(self.request.user)


class BaseGroupFilteredViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsGroupMember]

    def get_queryset(self):
        if self.request.user.is_superuser:
            return self.queryset
        return self.queryset.filter(group__members=self.request.user).distinct()


class BaseProductViewSet(BaseGroupFilteredViewSet):
    queryset = BaseProduct.objects.all()
    serializer_class = BaseProductSerializer

class ProductEntryViewSet(BaseGroupFilteredViewSet):
    queryset = ProductEntry.objects.all()
    serializer_class = ProductEntrySerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class DishViewSet(BaseGroupFilteredViewSet):
    queryset = Dish.objects.all()
    serializer_class = DishSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class EmployeeViewSet(BaseGroupFilteredViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer

class EmployeeShiftViewSet(BaseGroupFilteredViewSet):
    queryset = EmployeeShift.objects.all()
    serializer_class = EmployeeShiftSerializer

class SaleViewSet(BaseGroupFilteredViewSet):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer

class OperatingExpenseViewSet(BaseGroupFilteredViewSet):
    queryset = OperatingExpense.objects.all()
    serializer_class = OperatingExpenseSerializer

class SpoilageViewSet(BaseGroupFilteredViewSet):
    queryset = Spoilage.objects.all()
    serializer_class = SpoilageSerializer


class DailyFinanceReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        group_id = request.query_params.get('group_id')
        date_str = request.query_params.get('date')

        if not group_id or not date_str:
            return Response({"error": "Укажите параметры group_id и date"}, status=status.HTTP_400_BAD_REQUEST)

        if not request.user.is_superuser:
            is_member = WorkGroup.objects.filter(id=group_id, members=request.user).exists()
            if not is_member:
                return Response(
                    {"error": "Доступ запрещен. Вы не являетесь сотрудником этой торговой точки!"}, 
                    status=status.HTTP_403_FORBIDDEN
                )

        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response({"error": "Неверный формат даты. Используйте YYYY-MM-DD"}, status=status.HTTP_400_BAD_REQUEST)

        sales = Sale.objects.filter(group_id=group_id, sale_date=target_date)
        total_revenue = sum(sale.total_revenue for sale in sales)
        total_food_cost = sum(sale.total_cogs for sale in sales)

        shifts = EmployeeShift.objects.filter(group_id=group_id, date=target_date)
        total_salary_expense = sum(shift.total_payout for shift in shifts)

        fixed_expenses = OperatingExpense.objects.filter(group_id=group_id, expense_date=target_date).aggregate(Sum('amount'))['amount__sum'] or 0

        spoilages = Spoilage.objects.filter(group_id=group_id, spoilage_date=target_date)
        total_spoilage_loss = sum(spoilage.lost_money for spoilage in spoilages)

        net_profit = total_revenue - total_food_cost - total_salary_expense - fixed_expenses - total_spoilage_loss

        return Response({
            "date": date_str,
            "group_id": int(group_id),
            "metrics": {
                "total_revenue": float(total_revenue),
                "total_food_cost": float(total_food_cost),
                "total_salary_expense": float(total_salary_expense),
                "operating_expenses": float(fixed_expenses),
                "spoilage_losses": float(total_spoilage_loss),
                "net_profit": float(net_profit)
            }
        })