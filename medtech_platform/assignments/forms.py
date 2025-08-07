from django import forms
from .models import Assignment
from users.models import CustomUser  # Importez votre modèle CustomUser

class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ['user', 'project', 'role', 'weekly_hours', 'start_date', 'end_date']
    
    def __init__(self, *args, **kwargs):
        self.project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)
        
        if self.project:
            # Ne montrer que les collaborateurs assignés au projet
            self.fields['user'].queryset = self.project.collaborators.all()
            
            # Exclure ceux déjà assignés
            existing_assignments = Assignment.objects.filter(project=self.project)
            existing_users = existing_assignments.values_list('user', flat=True)
            self.fields['user'].queryset = self.fields['user'].queryset.exclude(
                id__in=existing_users
            )