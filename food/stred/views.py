import logging
from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Sum, F
from decimal import Decimal
from django.contrib.auth.models import User
from .models import *
from .serializers import *
from .permissions import IsGroupMemberOrAdmin

logger = logging.getLogger(__name__)

class BaseMultiTenantViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsGroupMemberOrAdmin]

    def get_queryset(self):
        user = self.request.user
        group_param = self.request.query_params.get('group')  # получаем параметр group из URL
        
        # Для админов и суперпользователей
        if user.is_superuser or (hasattr(user, 'employee_profile') and user.employee_profile.position == 'admin'):
            qs = self.queryset.all()
            if group_param:
                qs = qs.filter(group_id=group_param)
            return qs.order_by('id')
        
        # Для обычных кассиров - только свои группы
        if hasattr(self.queryset.model, 'group'):
            qs = self.queryset.filter(group__members=user)
        else:
            qs = self.queryset.filter(members=user)
        
        # Если кассир передал group, проверяем, что он в этой группе (доп. безопасность)
        if group_param:
            qs = qs.filter(group_id=group_param)
        
        return qs.order_by('id')

class WorkGroupViewSet(BaseMultiTenantViewSet):
    queryset = WorkGroup.objects.all()
    serializer_class = WorkGroupSerializer

class BaseProductViewSet(BaseMultiTenantViewSet):
    queryset = BaseProduct.objects.select_related('group').all()
    serializer_class = BaseProductSerializer

class ProductEntryViewSet(BaseMultiTenantViewSet):
    queryset = ProductEntry.objects.select_related('group', 'base_product', 'author').all()
    serializer_class = ProductEntrySerializer

class DishViewSet(BaseMultiTenantViewSet):
    queryset = Dish.objects.select_related('group', 'author').prefetch_related('ingredients__base_product').all()
    serializer_class = DishSerializer

class EmployeeViewSet(BaseMultiTenantViewSet):
    queryset = Employee.objects.select_related('group', 'user').all()
    serializer_class = EmployeeSerializer

class EmployeeShiftViewSet(BaseMultiTenantViewSet):
    queryset = EmployeeShift.objects.select_related('group', 'employee').all()
    serializer_class = EmployeeShiftSerializer

class SaleViewSet(BaseMultiTenantViewSet):
    queryset = Sale.objects.select_related('group', 'dish').all()
    serializer_class = SaleSerializer

class OperatingExpenseViewSet(BaseMultiTenantViewSet):
    queryset = OperatingExpense.objects.select_related('group').all()
    serializer_class = OperatingExpenseSerializer

class SpoilageViewSet(BaseMultiTenantViewSet):
    queryset = Spoilage.objects.select_related('group', 'base_product').all()
    serializer_class = SpoilageSerializer

class UserMeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        role = 'cashier'
        if request.user.is_superuser:
            role = 'admin'
        elif hasattr(request.user, 'employee_profile'):
            role = request.user.employee_profile.position

        groups = WorkGroup.objects.filter(members=request.user).values('id', 'name')
        return Response({
            'username': request.user.username,
            'role': role,
            'groups': list(groups)
        })

class UsersListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        users = User.objects.all().values('id', 'username')
        return Response(users)

class DailyFinanceReportView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        date_str = request.query_params.get('date')
        group_id = request.query_params.get('group')

        is_admin = user.is_superuser or (hasattr(user, 'employee_profile') and user.employee_profile.position == 'admin')

        sales_qs = Sale.objects.select_related('dish').all()
        expenses_qs = OperatingExpense.objects.all()
        shifts_qs = EmployeeShift.objects.select_related('employee').all()
        spoilages_qs = Spoilage.objects.select_related('base_product').all()

        if date_str:
            sales_qs = sales_qs.filter(sale_date=date_str)
            expenses_qs = expenses_qs.filter(expense_date=date_str)
            shifts_qs = shifts_qs.filter(date=date_str)
            spoilages_qs = spoilages_qs.filter(spoilage_date=date_str)

        if group_id:
            sales_qs = sales_qs.filter(group_id=group_id)
            expenses_qs = expenses_qs.filter(group_id=group_id)
            shifts_qs = shifts_qs.filter(group_id=group_id)
            spoilages_qs = spoilages_qs.filter(group_id=group_id)
        elif not is_admin:
            sales_qs = sales_qs.filter(group__members=user)
            expenses_qs = expenses_qs.filter(group__members=user)
            shifts_qs = shifts_qs.filter(group__members=user)
            spoilages_qs = spoilages_qs.filter(group__members=user)

        total_revenue = sales_qs.aggregate(total=Sum(F('quantity') * F('price_per_unit')))['total'] or Decimal('0.00')
        total_food_cost = sum(s.total_cogs for s in sales_qs)
        total_salary = shifts_qs.aggregate(total=Sum(F('daily_rate') + F('bonus') - F('fine')))['total'] or Decimal('0.00')
        total_opex = expenses_qs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        total_spoilage = spoilages_qs.aggregate(total=Sum(F('quantity_g') * F('base_product__purchases__cost_per_g')))['total'] or Decimal('0.00')
        net_profit = total_revenue - (total_food_cost + total_salary + total_opex + total_spoilage)

        sales_details = sales_qs.values('dish__name').annotate(
            qty=Sum('quantity'),
            revenue=Sum(F('quantity') * F('price_per_unit'))
        )
        itemized_sales = [{'name': item['dish__name'], 'qty': item['qty'], 'rev': float(item['revenue'])} for item in sales_details]

        spoilage_details = spoilages_qs.values('base_product__name').annotate(
            qty=Sum('quantity_g'),
            lost=Sum(F('quantity_g') * F('base_product__purchases__cost_per_g'))
        )
        itemized_spoilage = [{'name': item['base_product__name'], 'qty': float(item['qty']), 'lost': float(item['lost'])} for item in spoilage_details]

        return Response({
            'total_revenue': float(total_revenue),
            'total_food_cost': float(total_food_cost),
            'total_salary_expense': float(total_salary),
            'operating_expenses': float(total_opex),
            'spoilage_losses': float(total_spoilage),
            'net_profit': float(net_profit),
            'details_sales': itemized_sales,
            'details_spoilage': itemized_spoilage
        })

class AddGroupMemberView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsGroupMemberOrAdmin]

    def post(self, request, group_id):
        try:
            group = WorkGroup.objects.get(pk=group_id)
        except WorkGroup.DoesNotExist:
            return Response({'error': 'Группа не найдена'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        if not (user.is_superuser or (hasattr(user, 'employee_profile') and user.employee_profile.position == 'admin') or group.members.filter(id=user.id).exists()):
            return Response({'error': 'Недостаточно прав'}, status=status.HTTP_403_FORBIDDEN)

        serializer = AddGroupMemberSerializer(data=request.data)
        if serializer.is_valid():
            user_id = serializer.validated_data['user_id']
            try:
                new_member = User.objects.get(pk=user_id)
            except User.DoesNotExist:
                return Response({'error': 'Пользователь не найден'}, status=status.HTTP_404_NOT_FOUND)
            group.members.add(new_member)
            return Response({'status': 'ok'})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, group_id):
        try:
            group = WorkGroup.objects.get(pk=group_id)
        except WorkGroup.DoesNotExist:
            return Response({'error': 'Группа не найдена'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        if not (user.is_superuser or (hasattr(user, 'employee_profile') and user.employee_profile.position == 'admin') or group.members.filter(id=user.id).exists()):
            return Response({'error': 'Недостаточно прав'}, status=status.HTTP_403_FORBIDDEN)

        serializer = AddGroupMemberSerializer(data=request.data)
        if serializer.is_valid():
            user_id = serializer.validated_data['user_id']
            try:
                member = User.objects.get(pk=user_id)
            except User.DoesNotExist:
                return Response({'error': 'Пользователь не найден'}, status=status.HTTP_404_NOT_FOUND)
            group.members.remove(member)
            return Response({'status': 'ok'})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)