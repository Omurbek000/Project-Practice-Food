from rest_framework import serializers
from django.contrib.auth.models import User
from .models import WorkGroup, ProductEntry

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'password', 'email']

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password']
        )
        return user

class WorkGroupSerializer(serializers.ModelSerializer):
    members = UserSerializer(many=True, read_only=True)
    # Поле для добавления друга/пользователя по его ID
    user_to_add = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = WorkGroup
        fields = ['id', 'name', 'members', 'user_to_add']

    def update(self, instance, validated_data):
        user_id = validated_data.pop('user_to_add', None)
        if user_id:
            try:
                user = User.objects.get(id=user_id)
                instance.members.add(user)
            except User.DoesNotExist:
                raise serializers.ValidationError({"user_to_add": "Пользователь с таким ID не найден."})
        return super().update(instance, validated_data)

class ProductEntrySerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    usable_weight_g = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    real_cost_per_kg = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = ProductEntry
        fields = [
            'id', 'author', 'group', 'product_name', 'purchase_date',
            'total_weight_g', 'waste_weight_g', 'total_price',
            'usable_weight_g', 'real_cost_per_kg', 'created_at'
        ]

    def validate(self, data):
        if data['waste_weight_g'] > data['total_weight_g']:
            raise serializers.ValidationError("Вес отходов не может превышать общий вес покупки!")
        return data