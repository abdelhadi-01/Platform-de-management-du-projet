from django.db import models
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator
from users.models import CustomUser
from projects.models import Project
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

class Assignment(models.Model):
    ROLE_CHOICES = [
        ('DEV', _('Développeur')),
        ('DESIGNER', _('Designer')),
        ('QA', _('Quality Assurance')),
        ('PM', _('Project Manager')),
        ('OTHER', _('Autre')),
    ]

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='user_assignments')
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='project_assignments''assignments'  # Nom unique
    )
    
    weekly_hours = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(80)],
        verbose_name=_('Heures/semaine'),
        help_text=_("Nombre d'heures allouées par semaine (1-80)")
    )
    
    role = models.CharField(  # Renommez de 'role_in_project' à 'role'
        max_length=100,
        choices=ROLE_CHOICES,
        default='DEV'
    )
    
    
    start_date = models.DateField(
        verbose_name=_('Date de début'),
        default=timezone.now
    )
    
    end_date = models.DateField(
        verbose_name=_('Date de fin'),
        null=True,
        blank=True
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name=_('Notes')
    )
    
    class Meta:
        verbose_name = _('Affectation')
        verbose_name_plural = _('Affectations')
        unique_together = ['user', 'project']
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.project.name} ({self.get_role_display()})"

    def get_absolute_url(self):
        return reverse('assignment_detail', kwargs={'pk': self.pk})

    def clean(self):
        super().clean()
        
        # Validation des dates
        if self.end_date and self.start_date > self.end_date:
            raise ValidationError({
                'end_date': _('La date de fin doit être postérieure à la date de début')
            })
            
        # Vérification des conflits d'affectation
        conflicts = Assignment.objects.filter(
            user=self.user,
            project=self.project
        ).exclude(pk=self.pk)
        
        if conflicts.exists():
            raise ValidationError(
                _('Cet utilisateur est déjà affecté à ce projet')
            )

        # Validation de la charge de travail
        if hasattr(self.user, 'weekly_availability'):
            total_hours = self.user.assignments.exclude(pk=self.pk).aggregate(
                total=models.Sum('weekly_hours')
            )['total'] or 0
            
            if total_hours + self.weekly_hours > self.user.weekly_availability:
                raise ValidationError({
                    'weekly_hours': _(
                        f"Dépassement de la disponibilité hebdomadaire "
                        f"(Max: {self.user.weekly_availability}h, Total: {total_hours + self.weekly_hours}h)"
                    )
                })

    @property
    def is_active(self):
        """Vérifie si l'affectation est active"""
        today = timezone.now().date()
        return (self.end_date is None) or (self.end_date >= today)

    @property
    def progress(self):
        """Calcule le pourcentage d'avancement"""
        # Implémentez votre logique métier ici
        return 0