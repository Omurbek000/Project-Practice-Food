from rest_framework import serializers
from django.contrib.auth.models import User
from .models import *
from decimal import Decimal

class WorkGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkGroup
        fields = ['id', 'name']
        read_only_fields = ['id']

class BaseProductSerializer(serializers.ModelSerializer):
    latest_cost_per_g = serializers.ReadOnlyField()
    group_name = serializers.ReadOnlyField(source='group.name')

    class Meta:
        model = BaseProduct
        fields = '__all__'
        read_only_fields = ['id']

class ProductEntrySerializer(serializers.ModelSerializer):
    usable_weight_g = serializers.ReadOnlyField()
    cost_per_g = serializers.ReadOnlyField()
    group_name = serializers.ReadOnlyField(source='group.name')
    base_product_name = serializers.ReadOnlyField(source='base_product.name')

    class Meta:
        model = ProductEntry
        fields = '__all__'
        read_only_fields = ['id', 'author', 'usable_weight_g', 'cost_per_g']

    def validate(self, data):
        if data['total_weight_g'] <= 0:
            raise serializers.ValidationError("Вес должен быть положительным")
        return data

class DishIngredientSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source='base_product.name')
    cost = serializers.ReadOnlyField()

    class Meta:
        model = DishIngredient
        fields = ['id', 'base_product', 'product_name', 'weight_raw_g', 'weight_cooked_g', 'cost']

class DishSerializer(serializers.ModelSerializer):
    ingredients = DishIngredientSerializer(many=True)
    total_cost = serializers.ReadOnlyField()
    total_weight_cooked = serializers.ReadOnlyField()
    cost_per_100g = serializers.ReadOnlyField()
    group_name = serializers.ReadOnlyField(source='group.name')

    class Meta:
        model = Dish
        fields = ['id', 'group', 'group_name', 'name', 'price', 'ingredients', 'total_cost', 'total_weight_cooked', 'cost_per_100g']
        read_only_fields = ['id', 'author']

    def create(self, validated_data):
        ingredients_data = validated_data.pop('ingredients')
        dish = Dish.objects.create(**validated_data)
        for ing in ingredients_data:
            DishIngredient.objects.create(dish=dish, **ing)
        return dish

    def update(self, instance, validated_data):
        ingredients_data = validated_data.pop('ingredients', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if ingredients_data is not None:
            instance.ingredients.all().delete()
            for ing in ingredients_data:
                DishIngredient.objects.create(dish=instance, **ing)
        return instance

class EmployeeSerializer(serializers.ModelSerializer):
    total_earned = serializers.SerializerMethodField()
    group_name = serializers.ReadOnlyField(source='group.name')

    class Meta:
        model = Employee
        fields = '__all__'
        read_only_fields = ['id']

    def validate_user(self, value):
        if value and Employee.objects.filter(user=value).exclude(id=getattr(self.instance, 'id', None)).exists():
            raise serializers.ValidationError("Этот пользователь уже привязан к другому сотруднику")
        return value

    def get_total_earned(self, obj):
        # Вычисляем сумму в Python, чтобы избежать проблем с агрегацией
        total = sum(shift.daily_rate + shift.bonus - shift.fine for shift in obj.employeeshift_set.all())
        return float(total)

class EmployeeShiftSerializer(serializers.ModelSerializer):
    employee_name = serializers.ReadOnlyField(source='employee.name')
    total_payout = serializers.ReadOnlyField()
    group_name = serializers.ReadOnlyField(source='group.name')

    class Meta:
        model = EmployeeShift
        fields = '__all__'
        read_only_fields = ['id']

class SaleSerializer(serializers.ModelSerializer):
    total_revenue = serializers.ReadOnlyField()
    total_cogs = serializers.ReadOnlyField()
    group_name = serializers.ReadOnlyField(source='group.name')
    dish_name = serializers.ReadOnlyField(source='dish.name')

    class Meta:
        model = Sale
        fields = '__all__'
        read_only_fields = ['id']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError("Количество должно быть не менее 1")
        return value

class OperatingExpenseSerializer(serializers.ModelSerializer):
    group_name = serializers.ReadOnlyField(source='group.name')

    class Meta:
        model = OperatingExpense
        fields = '__all__'
        read_only_fields = ['id']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Сумма должна быть положительной")
        return value

class SpoilageSerializer(serializers.ModelSerializer):
    lost_value = serializers.ReadOnlyField()
    group_name = serializers.ReadOnlyField(source='group.name')
    base_product_name = serializers.ReadOnlyField(source='base_product.name')

    class Meta:
        model = Spoilage
        fields = '__all__'
        read_only_fields = ['id']

    def validate_quantity_g(self, value):
        if value <= 0:
            raise serializers.ValidationError("Количество списания должно быть положительным")
        return value

class AddGroupMemberSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username']