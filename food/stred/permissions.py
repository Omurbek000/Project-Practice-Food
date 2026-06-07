from rest_framework import permissions

class IsGroupMember(permissions.BasePermission):
    """Доступ разрешен только участникам конкретной группы"""
    
    def has_object_permission(self, request, view, obj):
        # Если проверяем объект группы
        if hasattr(obj, 'members'):
            return obj.members.filter(id=request.user.id).exists()
        # Если проверяем запись продукта, привязанную к группе
        if hasattr(obj, 'group'):
            return obj.group.members.filter(id=request.user.id).exists()
        return False