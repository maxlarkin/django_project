# tasks/models.py
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class Project(models.Model):
    """Проект с участниками"""
    title = models.CharField(max_length=255, verbose_name="Название проекта")
    description = models.TextField(blank=True, verbose_name="Описание")
    creator = models.ForeignKey(User, on_delete=models.CASCADE, 
                                related_name='created_projects', 
                                verbose_name="Создатель")
    members = models.ManyToManyField(User, related_name='projects',
                                     verbose_name="Участники")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Task(models.Model):
    """Задача в проекте"""
    STATUS_CHOICES = [
        ('todo', 'К выполнению'),
        ('in_progress', 'В процессе'),
        ('in_review', 'На проверке'),
        ('done', 'Завершено'),
        ('cancelled', 'Отменено'),
    ]

    PRIORITY_CHOICES = [
        (1, 'Низкий'),
        (2, 'Средний'),
        (3, 'Высокий'),
        (4, 'Критический'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, 
                                related_name='tasks', 
                                verbose_name="Проект")
    title = models.CharField(max_length=255, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, 
                             default='todo', verbose_name="Статус")
    priority = models.IntegerField(choices=PRIORITY_CHOICES, 
                                   default=2, verbose_name="Приоритет")
    author = models.ForeignKey(User, on_delete=models.CASCADE, 
                               related_name='authored_tasks',
                               verbose_name="Автор")
    assignee = models.ForeignKey(User, on_delete=models.SET_NULL, 
                                 null=True, blank=True,
                                 related_name='assigned_tasks',
                                 verbose_name="Исполнитель")
    due_date = models.DateTimeField(null=True, blank=True, 
                                    verbose_name="Дедлайн")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        verbose_name = "Задача"
        verbose_name_plural = "Задачи"
        ordering = ['-priority', 'due_date', '-created_at']
        indexes = [
            models.Index(fields=['project', 'status']),
            models.Index(fields=['assignee', 'status']),
            models.Index(fields=['due_date']),
        ]

    def __str__(self):
        return f"[{self.get_priority_display()}] {self.title}"


class TaskComment(models.Model):
    """Комментарий к задаче"""
    task = models.ForeignKey(Task, on_delete=models.CASCADE, 
                            related_name='comments',
                            verbose_name="Задача")
    author = models.ForeignKey(User, on_delete=models.CASCADE,
                              verbose_name="Автор")
    text = models.TextField(verbose_name="Текст комментария")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ['created_at']

    def __str__(self):
        return f"Комментарий {self.author} к {self.task.title}"


class TaskAttachment(models.Model):
    """Вложение к задаче"""
    task = models.ForeignKey(Task, on_delete=models.CASCADE,
                            related_name='attachments',
                            verbose_name="Задача")
    file = models.FileField(upload_to='task_attachments/%Y/%m/%d/')
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                                   null=True, verbose_name="Загрузил")
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="Загружено")

    class Meta:
        verbose_name = "Вложение"
        verbose_name_plural = "Вложения"

    def __str__(self):
        return f"Вложение {self.file.name}"