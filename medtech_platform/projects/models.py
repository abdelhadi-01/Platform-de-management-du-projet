from django.db import models
from users.models import CustomUser
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator

from django.db import models

from users.models import CustomUser
from django.db.models import Q
class Project(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    project_manager = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'role': 'PROJECT_MANAGER'},
        related_name='managed_projects'
    )
    collaborators = models.ManyToManyField(
        CustomUser,
        limit_choices_to={'role': 'COLLABORATOR'},
        related_name='projects',
        blank=True
    )
    assignments = models.ManyToManyField(
        'assignments.Assignment',
        related_name='projects',
        blank=True
    )
    def can_user_access(self, user):
        """
        Vérifie si l'utilisateur a accès à ce projet
        """
        return (
            user.is_superuser or
            user == self.project_manager or
            user in self.collaborators.all()
        )
    @classmethod
    def visible_to_user(cls, user):
        """
        Retourne les projets visibles pour l'utilisateur:
        - Les superusers voient tous les projets
        - Les managers voient leurs projets
        - Les collaborateurs voient les projets auxquels ils sont assignés
        """
        if user.is_superuser:
            return cls.objects.all()
        
        return cls.objects.filter(
            Q(project_manager=user) | 
            Q(collaborators=user),
            is_active=True
        ).distinct()

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-start_date']
    @property
    def is_ended(self):
        """Vérifie si le projet est terminé (date de fin dépassée)"""
        return self.end_date and self.end_date < timezone.now().date()
    
    @property
    def css_class(self):
        """Retourne la classe CSS en fonction de l'état du projet"""
        return 'project-ended' if self.is_ended else ''
    def get_assigned_users_display(self):
        """Retourne une liste des utilisateurs assignés avec leurs couleurs"""
        users = list(self.collaborators.all())
        if self.project_manager:
            users.append(self.project_manager)
        
        return [
            {
                'id': user.id,
                'name': user.get_full_name(),
                'color': user.calendar_color,
                'role': 'Manager' if user == self.project_manager else 'Collaborator'
            }
            for user in users
        ]
class Collaborator(models.Model):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'COLLABORATOR'},
        related_name='collaborator_profile'
    )
    specialization = models.CharField(max_length=100, blank=True)
    hourly_rate = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.get_full_name()} ({self.specialization})"

    class Meta:
        verbose_name = "Collaborateur"
        verbose_name_plural = "Collaborateurs"


class Task(models.Model):
    STATUS_CHOICES = [
        (0, 'Non commencé'),
        (1, 'En cours'),
        (2, 'En revue'),
        (3, 'Terminé'),
    ]
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    estimated_hours = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(200)],
        help_text="Nombre d'heures estimées pour la tâche"
    )
    actual_hours = models.PositiveIntegerField(default=0)
    project = models.ForeignKey(
        Project, 
        on_delete=models.CASCADE, 
        related_name='tasks'
    )
    assigned_to = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'COLLABORATOR'},
        related_name='tasks'
    )
    status = models.PositiveSmallIntegerField(
        choices=STATUS_CHOICES, 
        default=1
    )
    deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Tâche"
        verbose_name_plural = "Tâches"
    
    class Task(models.Model):
     STATUS_CHOICES = [
        (1, 'En attente'),
        (2, 'En cours'),
        (3, 'Terminé'),
    ]
    
    def get_status_color(self):
        return {
            1: 'secondary',
            2: 'warning',
            3: 'success'
        }.get(self.status, 'light')
    class Meta:
        permissions = [
            ("change_task_status", "Peut modifier le statut des tâches"),
        ]

from django.db import models
from users.models import CustomUser
from .models import Task

class AvailabilityEvent(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, null=True, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    event_type = models.CharField(max_length=20, choices=[
        ('availability', 'Disponibilité'),
        ('task', 'Tâche'),
        ('time_off', 'Congé')
    ])
    color = models.CharField(max_length=7, default='#4287f5')
    hours = models.FloatField(default=0)

    class Meta:
        ordering = ['start_date']
