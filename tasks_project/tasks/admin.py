from django.contrib import admin
from .models import Project, Task, TaskComment, TaskAttachment


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'creator', 'get_members_count', 'created_at')
    list_filter = ('created_at', 'creator')
    search_fields = ('title', 'description')
    filter_horizontal = ('members',)
    readonly_fields = ('created_at', 'updated_at')

    def get_members_count(self, obj):
        return obj.members.count()
    get_members_count.short_description = 'Участников'


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'status', 'priority', 'assignee', 'due_date')
    list_filter = ('status', 'priority', 'created_at', 'project')
    search_fields = ('title', 'description')
    readonly_fields = ('author', 'created_at', 'updated_at')
    list_editable = ('status', 'priority', 'assignee')

    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'description', 'project')
        }),
        ('Статус', {
            'fields': ('status', 'priority')
        }),
        ('Ответственность', {
            'fields': ('author', 'assignee')
        }),
        ('Сроки', {
            'fields': ('due_date',)
        }),
        ('Метаданные', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user
        super().save_model(request, obj, form, change)


@admin.register(TaskComment)
class TaskCommentAdmin(admin.ModelAdmin):
    list_display = ('get_task', 'author', 'created_at')
    list_filter = ('created_at', 'author')
    search_fields = ('text', 'task__title')
    readonly_fields = ('author', 'created_at', 'updated_at')

    def get_task(self, obj):
        return obj.task.title
    get_task.short_description = 'Задача'


@admin.register(TaskAttachment)
class TaskAttachmentAdmin(admin.ModelAdmin):
    list_display = ('get_task', 'file', 'uploaded_by', 'uploaded_at')
    list_filter = ('uploaded_at', 'uploaded_by')
    search_fields = ('file', 'task__title')
    readonly_fields = ('uploaded_by', 'uploaded_at')

    def get_task(self, obj):
        return obj.task.title
    get_task.short_description = 'Задача'