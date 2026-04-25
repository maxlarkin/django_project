# tasks/permissions.py
from rest_framework.permissions import BasePermission


class IsProjectMember(BasePermission):
    """Только участники проекта могут видеть его задачи"""
    def has_object_permission(self, request, view, obj):
        # obj - это Task, нужно проверить доступ к project
        return obj.project.members.filter(id=request.user.id).exists()


class IsProjectOwner(BasePermission):
    """Только владелец проекта может управлять проектом"""
    def has_object_permission(self, request, view, obj):
        if isinstance(obj, Task):
            return obj.project.creator == request.user
        return obj.creator == request.user


class CanEditTask(BasePermission):
    """Права на редактирование задачи"""
    def has_object_permission(self, request, view, obj):
        if request.method in ['DELETE']:
            # Только владелец проекта или автор может удалить
            return obj.project.creator == request.user or obj.author == request.user
        
        if request.method in ['PATCH', 'PUT']:
            # Исполнитель может менять статус и приоритет
            # Автор может менять описание
            # Владелец может менять всё
            if obj.project.creator == request.user:
                return True
            if obj.assignee == request.user:
                # Исполнитель может менять статус и приоритет
                if 'status' in request.data or 'priority' in request.data:
                    return True
            if obj.author == request.user:
                return True
        
        return False


class CanManageProjectMembers(BasePermission):
    """Только владелец проекта может управлять участниками"""
    def has_object_permission(self, request, view, obj):
        return obj.creator == request.user
