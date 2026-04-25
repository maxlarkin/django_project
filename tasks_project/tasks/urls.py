from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ProjectViewSet, TaskViewSet, TaskCommentViewSet,
    ProjectListView, ProjectDetailView, TaskCreateView,
    TaskDetailView, AddCommentView
)

router = DefaultRouter()
router.register(r'projects', ProjectViewSet, basename='project')
router.register(r'tasks', TaskViewSet, basename='task')

urlpatterns = [
    path('', include(router.urls)),
    # Веб-интерфейс
    path('web/projects/', ProjectListView.as_view(), name='project-list'),
    path('web/projects/<int:pk>/', ProjectDetailView.as_view(), name='project-detail'),
    path('web/tasks/create/', TaskCreateView.as_view(), name='task-create'),
    path('web/tasks/<int:pk>/', TaskDetailView.as_view(), name='task-detail'),
    path('web/tasks/<int:pk>/comment/', AddCommentView.as_view(), name='add-comment'),
]
