# tasks/serializers.py
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Project, Task, TaskComment, TaskAttachment


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']
        read_only_fields = ['id']


class TaskCommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = TaskComment
        fields = ['id', 'author', 'text', 'created_at', 'updated_at']
        read_only_fields = ['id', 'author', 'created_at', 'updated_at']

    def create(self, validated_data):
        validated_data['author'] = self.context['request'].user
        return super().create(validated_data)


class TaskAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = UserSerializer(read_only=True)

    class Meta:
        model = TaskAttachment
        fields = ['id', 'file', 'uploaded_by', 'uploaded_at']
        read_only_fields = ['id', 'uploaded_by', 'uploaded_at']

    def create(self, validated_data):
        validated_data['uploaded_by'] = self.context['request'].user
        return super().create(validated_data)


class TaskSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    assignee = UserSerializer(read_only=True)
    assignee_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='assignee',
        write_only=True,
        required=False,
        allow_null=True
    )
    comments = TaskCommentSerializer(many=True, read_only=True)
    attachments = TaskAttachmentSerializer(many=True, read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Task
        fields = [
            'id', 'project', 'title', 'description', 'status', 'status_display',
            'priority', 'priority_display', 'author', 'assignee', 'assignee_id',
            'due_date', 'created_at', 'updated_at', 'comments', 'attachments'
        ]
        read_only_fields = ['id', 'author', 'created_at', 'updated_at', 'comments', 'attachments']

    def validate_assignee_id(self, value):
        """Проверяем, что назначаемый - участник проекта"""
        if value is None:
            return value
        project_id = self.initial_data.get('project')
        if project_id and not Project.objects.filter(
            id=project_id, members=value
        ).exists():
            raise serializers.ValidationError(
                "Назначаемый должен быть участником проекта."
            )
        return value

    def create(self, validated_data):
        validated_data['author'] = self.context['request'].user
        return super().create(validated_data)


class ProjectSerializer(serializers.ModelSerializer):
    creator = UserSerializer(read_only=True)
    members = UserSerializer(many=True, read_only=True)
    member_ids = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source='members',
        many=True,
        write_only=True,
        required=False
    )
    tasks_count = serializers.SerializerMethodField()
    open_tasks_count = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            'id', 'title', 'description', 'creator', 'members', 'member_ids',
            'tasks_count', 'open_tasks_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'members', 'created_at', 'updated_at',
                           'tasks_count', 'open_tasks_count']

    def get_tasks_count(self, obj):
        return obj.tasks.count()

    def get_open_tasks_count(self, obj):
        return obj.tasks.exclude(status__in=['done', 'cancelled']).count()

    def create(self, validated_data):
        validated_data['creator'] = self.context['request'].user
        members = validated_data.pop('members', [])
        project = super().create(validated_data)
        project.members.add(validated_data['creator'])
        project.members.add(*members)
        return project


class ProjectDetailSerializer(ProjectSerializer):
    """Расширенный сериализатор проекта с задачами"""
    tasks = TaskSerializer(many=True, read_only=True)

    class Meta(ProjectSerializer.Meta):
        fields = ProjectSerializer.Meta.fields + ['tasks']