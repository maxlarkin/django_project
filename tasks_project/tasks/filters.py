from django_filters import rest_framework as filters
from .models import Task, Project


class TaskFilter(filters.FilterSet):
    """Фильтр для задач"""
    project = filters.NumberFilter(field_name='project__id')
    status = filters.ChoiceFilter(choices=Task.STATUS_CHOICES)
    priority = filters.NumberFilter()
    priority_min = filters.NumberFilter(field_name='priority', lookup_expr='gte')
    priority_max = filters.NumberFilter(field_name='priority', lookup_expr='lte')
    assignee = filters.NumberFilter(field_name='assignee__id')
    author = filters.NumberFilter(field_name='author__id')
    due_date_before = filters.DateTimeFilter(field_name='due_date', lookup_expr='lte')
    due_date_after = filters.DateTimeFilter(field_name='due_date', lookup_expr='gte')
    
    class Meta:
        model = Task
        fields = ['project', 'status', 'priority', 'assignee', 'author']


class ProjectFilter(filters.FilterSet):
    """Фильтр для проектов"""
    creator = filters.NumberFilter(field_name='creator__id')
    title = filters.CharFilter(lookup_expr='icontains')
    
    class Meta:
        model = Project
        fields = ['creator', 'title']