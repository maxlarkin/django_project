from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from django.db.models import Q

from .models import Project, Task, TaskComment, TaskAttachment
from .serializers import (
    ProjectSerializer, ProjectDetailSerializer, TaskSerializer,
    TaskCommentSerializer, TaskAttachmentSerializer
)
from .permissions import (
    IsProjectMember, IsProjectOwner, CanEditTask, CanManageProjectMembers
)
from .filters import TaskFilter, ProjectFilter


class ProjectViewSet(viewsets.ModelViewSet):
    """ViewSet для управления проектами"""
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProjectFilter
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'title']
    ordering = ['-created_at']

    def get_queryset(self):
        """Возвращаем только проекты, где пользователь - участник или владелец"""
        return Project.objects.filter(members=self.request.user).distinct()

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProjectDetailSerializer
        return ProjectSerializer

    @action(detail=True, methods=['post', 'delete'], 
            permission_classes=[IsAuthenticated, CanManageProjectMembers])
    def add_member(self, request, pk=None):
        """Добавить участника в проект"""
        project = self.get_object()
        if request.method == 'DELETE':
            user_id = request.data.get('user_id')
            project.members.remove(user_id)
            return Response({'status': 'Участник удален'})
        
        user_id = request.data.get('user_id')
        project.members.add(user_id)
        return Response({'status': 'Участник добавлен'})

    @action(detail=True, methods=['get'],
            permission_classes=[IsAuthenticated, IsProjectMember])
    def members(self, request, pk=None):
        """Получить список участников проекта"""
        project = self.get_object()
        from .serializers import UserSerializer
        serializer = UserSerializer(project.members.all(), many=True)
        return Response(serializer.data)


class TaskViewSet(viewsets.ModelViewSet):
    """ViewSet для управления задачами"""
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated, IsProjectMember, CanEditTask]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TaskFilter
    search_fields = ['title', 'description']
    ordering_fields = ['priority', 'due_date', 'created_at']
    ordering = ['-priority', 'due_date']

    def get_queryset(self):
        """Возвращаем только задачи из проектов пользователя"""
        return Task.objects.filter(project__members=self.request.user).distinct()

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=True, methods=['get', 'post'])
    def comments(self, request, pk=None):
        """Получить комментарии или добавить новый"""
        task = self.get_object()
        
        if request.method == 'POST':
            serializer = TaskCommentSerializer(
                data=request.data,
                context={'request': request}
            )
            if serializer.is_valid():
                serializer.save(task=task, author=request.user)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Мини-вьюшки для интерфейса на основе шаблонов

@method_decorator(login_required, name='dispatch')
class ProjectListView(View):
    """Список проектов для веб-интерфейса"""
    def get(self, request):
        projects = Project.objects.filter(members=request.user)
        return render(request, 'tasks/project_list.html', {'projects': projects})


@method_decorator(login_required, name='dispatch')
class ProjectDetailView(View):
    """Детальная страница проекта для веб-интерфейса"""
    def get(self, request, pk):
        project = get_object_or_404(Project, pk=pk, members=request.user)
        tasks = project.tasks.all()
        return render(request, 'tasks/project_detail.html', {
            'project': project,
            'tasks': tasks
        })


@method_decorator(login_required, name='dispatch')
class TaskCreateView(View):
    """Создание задачи через веб-форму"""
    def get(self, request):
        # Получаем проекты, где пользователь участник
        projects = Project.objects.filter(members=request.user)
        users = request.user.__class__.objects.filter(
            id__in=projects.values_list('members__id', flat=True)
        ).distinct()
        return render(request, 'tasks/task_form.html', {
            'projects': projects,
            'users': users,
            'action': 'Создать'
        })
    
    def post(self, request):
        project_id = request.POST.get('project')
        title = request.POST.get('title')
        description = request.POST.get('description')
        status = request.POST.get('status', 'todo')
        priority = request.POST.get('priority', 2)
        assignee_id = request.POST.get('assignee') or None
        due_date = request.POST.get('due_date') or None
        
        project = get_object_or_404(Project, id=project_id, members=request.user)
        assignee = None
        if assignee_id:
            assignee = get_object_or_404(request.user.__class__, id=assignee_id)
            
        task = Task.objects.create(
            project=project,
            title=title,
            description=description,
            status=status,
            priority=priority,
            author=request.user,
            assignee=assignee,
            due_date=due_date
        )
        return redirect('task-detail', pk=task.pk)


@method_decorator(login_required, name='dispatch')
class TaskDetailView(View):
    """Детальная страница задачи для веб-интерфейса"""
    def get(self, request, pk):
        task = get_object_or_404(Task, pk=pk, project__members=request.user)
        return render(request, 'tasks/task_detail.html', {'task': task})
    
    def post(self, request):
        task = get_object_or_404(Task, pk=request.POST.get('task_id'), project__members=request.user)
        
        # Обновляем статус и приоритет
        new_status = request.POST.get('status')
        new_priority = request.POST.get('priority')
        new_description = request.POST.get('description')
        
        if new_status and new_status in dict(Task.STATUS_CHOICES):
            task.status = new_status
        if new_priority and int(new_priority) in [p[0] for p in Task.PRIORITY_CHOICES]:
            task.priority = int(new_priority)
        if new_description is not None:
            # Только автор или владелец может менять описание
            if task.author == request.user or task.project.creator == request.user:
                task.description = new_description
                
        task.save()
        return redirect('task-detail', pk=task.pk)


@method_decorator(login_required, name='dispatch')
class AddCommentView(View):
    """Добавление комментария к задаче"""
    def post(self, request):
        task_id = request.POST.get('task_id')
        text = request.POST.get('text')
        task = get_object_or_404(Task, id=task_id, project__members=request.user)
        
        TaskComment.objects.create(
            task=task,
            author=request.user,
            text=text
        )
        return redirect('task-detail', pk=task_id)
        
        comments = task.comments.all()
        serializer = TaskCommentSerializer(comments, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def add_attachment(self, request, pk=None):
        """Добавить вложение к задаче"""
        task = self.get_object()
        serializer = TaskAttachmentSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            serializer.save(task=task, uploaded_by=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def change_status(self, request, pk=None):
        """Изменить статус задачи"""
        task = self.get_object()
        new_status = request.data.get('status')
        
        if new_status not in dict(Task.STATUS_CHOICES):
            return Response(
                {'error': 'Неверный статус'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        task.status = new_status
        task.save()
        serializer = self.get_serializer(task)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def change_priority(self, request, pk=None):
        """Изменить приоритет задачи"""
        task = self.get_object()
        new_priority = request.data.get('priority')
        
        if new_priority not in [p[0] for p in Task.PRIORITY_CHOICES]:
            return Response(
                {'error': 'Неверный приоритет'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        task.priority = new_priority
        task.save()
        serializer = self.get_serializer(task)
        return Response(serializer.data)


class TaskCommentViewSet(viewsets.ModelViewSet):
    """ViewSet для управления комментариями"""
    serializer_class = TaskCommentSerializer
    permission_classes = [IsAuthenticated, IsProjectMember]

    def get_queryset(self):
        task_id = self.kwargs.get('task_pk')
        return TaskComment.objects.filter(task_id=task_id)

    def perform_create(self, serializer):
        task_id = self.kwargs.get('task_pk')
        serializer.save(author=self.request.user, task_id=task_id)