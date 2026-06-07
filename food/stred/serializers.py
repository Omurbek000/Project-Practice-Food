from rest_framework import serializers
from .models import WorkGroup, BaseProduct, ProductEntry, Dish, DishIngredient, Sale, Spoilage, OperatingExpense, Employee, EmployeeShift

class WorkGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkGroup
        fields = '__all__'
        # ИСПРАВЛЕНИЕ: Говорим Django, что фронтенд не обязан присылать список пользователей сразу
        extra_kwargs = {
            'members': {'required': False}
        }

class BaseProductSerializer(serializers.ModelSerializer):
    latest_cost_per_g = serializers.ReadOnlyField()

    class Meta:
        model = BaseProduct
        fields = '__all__'

class ProductEntrySerializer(serializers.ModelSerializer):
    usable_weight_g = serializers.ReadOnlyField()
    cost_per_g = serializers.ReadOnlyField()

    class Meta:
        model = ProductEntry
        fields = '__all__'
        # ИСПРАВЛЕНИЕ: Автор подставится автоматически на бэкенде, фронтенду его слать не нужно
        read_only_fields = ['author']

class DishIngredientSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source='base_product.name')
    weight_cooked_g = serializers.ReadOnlyField()
    cost = serializers.ReadOnlyField()

    class Meta:
        model = DishIngredient
        fields = '__all__'

class DishSerializer(serializers.ModelSerializer):
    ingredients = DishIngredientSerializer(many=True, read_only=True)
    total_cost = serializers.ReadOnlyField()
    total_weight_cooked = serializers.ReadOnlyField()
    cost_per_100g = serializers.ReadOnlyField()

    class Meta:
        model = Dish
        fields = '__all__'
        # ИСПРАВЛЕНИЕ: Автор подставится автоматически на бэкенде, фронтенду его слать не нужно
        read_only_fields = ['author']

class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = '__all__'

class EmployeeShiftSerializer(serializers.ModelSerializer):
    employee_name = serializers.ReadOnlyField(source='employee.name')
    total_payout = serializers.ReadOnlyField()

    class Meta:
        model = EmployeeShift
        fields = '__all__'

class SaleSerializer(serializers.ModelSerializer):
    total_revenue = serializers.ReadOnlyField()
    total_cogs = serializers.ReadOnlyField()

    class Meta:
        model = Sale
        fields = '__all__'

class OperatingExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperatingExpense
        fields = '__all__'

class SpoilageSerializer(serializers.ModelSerializer):
    lost_money = serializers.ReadOnlyField()

    class Meta:
        model = Spoilage
        fields = '__all__'