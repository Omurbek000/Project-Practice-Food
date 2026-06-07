from rest_framework import viewsets, generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.contrib.auth.models import User

from .models import WorkGroup, ProductEntry
from .serializers import RegisterSerializer, WorkGroupSerializer, ProductEntrySerializer
from .permissions import IsGroupMember
from .filters import ProductEntryFilter
from .pagination import StandardResultsSetPagination

class RegisterView(generics.CreateAPIView):
    """Регистрация нового пользователя"""
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

class WorkGroupViewSet(viewsets.ModelViewSet):
    """Управление группами (друзья / команда)"""
    serializer_class = WorkGroupSerializer
    permission_classes = [IsAuthenticated, IsGroupMember]

    def get_queryset(self):
        # Показываем только те группы, в которых состоит текущий юзер
        return WorkGroup.objects.filter(members=self.request.user)

    def perform_create(self, serializer):
        # Создатель группы автоматически становится ее участником
        group = serializer.save()
        group.members.add(self.request.user)

class ProductEntryViewSet(viewsets.ModelViewSet):
    """Учет продуктов, расчет себестоимости и фильтрация истории"""
    serializer_class = ProductEntrySerializer
    permission_classes = [IsAuthenticated, IsGroupMember]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = ProductEntryFilter

    def get_queryset(self):
        # Записи только из тех групп, где состоит текущий пользователь
        return ProductEntry.objects.filter(group__members=self.request.user).distinct()

    def perform_create(self, serializer):
        # Проверяем, имеет ли право юзер добавлять записи в выбранную группу
        group = serializer.validated_data['group']
        if not group.members.filter(id=self.request.user.id).exists():
            raise PermissionError("Вы не состоите в этой группе.")
        serializer.save(author=self.request.user)