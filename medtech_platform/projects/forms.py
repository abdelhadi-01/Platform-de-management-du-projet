from django import forms
from .models import Project
from users.models import CustomUser
from .models import Task

class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['name', 'description', 'estimated_hours', 'deadline', 'assigned_to']
        widgets = {
            'deadline': forms.DateInput(attrs={'type': 'date'}),
        }
class ProjectForm(forms.ModelForm):
    collaborators = forms.ModelMultipleChoiceField(
        queryset=CustomUser.objects.filter(role='COLLABORATOR'),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Collaborateurs pouvant voir ce projet"
    )

    class Meta:
        model = Project
        fields = ['name', 'description', 'start_date', 'end_date', 'project_manager', 'collaborators']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['project_manager'].queryset = CustomUser.objects.filter(role='PROJECT_MANAGER')

