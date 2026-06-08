from rest_framework import permissions

class IsGroupMemberOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        # Суперпользователи имеют полный доступ
        if user.is_superuser:
            return True

        # Администраторы сети (у которых есть employee_profile с позицией admin)
        is_network_admin = hasattr(user, 'employee_profile') and user.employee_profile.position == 'admin'
        if is_network_admin:
            return True

        # Определяем, какие действия разрешены кассирам
        # Список вьюсетов, доступных только для чтения кассирам
        read_only_views = ['WorkGroupViewSet', 'BaseProductViewSet', 'DishViewSet', 'EmployeeViewSet']
        # Список вьюсетов, где кассиры могут создавать объекты (но только для своих групп)
        create_allowed_views = ['SaleViewSet', 'OperatingExpenseViewSet', 'SpoilageViewSet', 'EmployeeShiftViewSet']

        view_name = view.__class__.__name__

        if request.method in permissions.SAFE_METHODS:
            return True

        # Кассирам запрещено изменять/удалять справочники
        if view_name in read_only_views:
            return False

        # Кассирам разрешено создавать определённые сущности
        if view_name in create_allowed_views:
            # Дополнительная проверка на принадлежность группе будет в has_object_permission
            return True

        # Всё остальное запрещено для кассиров
        return False

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_superuser:
            return True
        if hasattr(user, 'employee_profile') and user.employee_profile.position == 'admin':
            return True

        # Для объектов с полем group проверяем, что пользователь состоит в этой группе
        if hasattr(obj, 'group'):
            return obj.group.members.filter(id=user.id).exists()
        # Для самой группы
        if hasattr(obj, 'members'):
            return obj.members.filter(id=user.id).exists()
        return False