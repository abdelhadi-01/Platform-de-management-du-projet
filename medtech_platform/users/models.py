from django.db import models
from datetime import date, timedelta
from django.db.models import Sum
# Create your models here.
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('ADMIN', 'Administrateur'),
        ('PROJECT_MANAGER', 'Chef de projet'),
        ('COLLABORATOR', 'Collaborateur'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='COLLABORATOR')
    weekly_availability = models.PositiveIntegerField(
        default=40,
        verbose_name="Disponibilité hebdomadaire (heures)",
        help_text="Nombre d'heures disponibles par semaine pour les tâches"
    )
    calendar_color = models.CharField(
        max_length=7,
        default='#4287f5',
        verbose_name="Couleur dans le calendrier"
    )

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    def clean(self):
        if self.weekly_availability > 168:  # 168 heures dans une semaine
            raise ValidationError("La disponibilité hebdomadaire ne peut pas dépasser 168 heures.")
    
    def current_workload(self):
        """Calcule la charge actuelle pour la semaine en cours"""
        today = date.today()
        start_of_week = today - timedelta(days=today.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        
        return self.tasks.filter(
            updated_at__date__range=[start_of_week, end_of_week]
        ).aggregate(
            total_hours=Sum('estimated_hours'),
            actual_hours=Sum('actual_hours')
        )
    
    def save(self, *args, **kwargs):
        if not self.calendar_color:
            colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF']
            self.calendar_color = colors[self.pk % len(colors)] if self.pk else '#36A2EB'
        super().save(*args, **kwargs)