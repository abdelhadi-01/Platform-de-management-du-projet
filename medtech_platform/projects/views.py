from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models
from django.views import View
from .models import Project
from .forms import ProjectForm
from users.models import CustomUser
from assignments.models import Assignment
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, Http404,NoReverseMatch
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Project
from django.utils import timezone
from .models import Project, Collaborator, Task,Q
from django.core.cache import cache
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from datetime import timedelta
from django.db.models import Sum
from django.views import generic
from datetime import datetime, timedelta
from django.utils.safestring import mark_safe
import calendar
from django.urls import reverse
from django.db.models import Count, Q 
import json
from django.contrib.auth.decorators import user_passes_test

@login_required
@login_required
def home_view(request):
    user = request.user
    context = {}
    
    # Projets pour les managers
    if user.role == 'PROJECT_MANAGER' or user.is_superuser:
        projects = Project.objects.filter(project_manager=user)
        context['managed_projects'] = projects
    
    # Affectations pour les collaborateurs
    if user.role == 'COLLABORATOR' or user.is_superuser:
        assignments = Assignment.objects.filter(user=user).annotate(
            task_count=Count('project__tasks', filter=Q(project__tasks__assigned_to=user))
        )
        context['assignments'] = assignments
    
    # Événements à venir (pour le badge)
    today = timezone.now().date()
    upcoming_tasks = Task.objects.filter(
        assigned_to=user,
        deadline__gte=today
    ).count()
    context['upcoming_events_count'] = upcoming_tasks
    
    return render(request, 'projects/home.html', context)
@login_required
@user_passes_test(lambda u: u.is_superuser)
def admin_ended_projects(request):
    ended_projects = Project.objects.filter(
        end_date__lt=timezone.now().date()
    ).order_by('-end_date')
    
    return render(request, 'projects/admin_ended_projects.html', {
        'ended_projects': ended_projects,
        'today': timezone.now().date()
    })

@login_required
def project_detail_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    user = request.user
    
    if not (user.is_superuser or 
            user == project.project_manager or 
            user in project.collaborators.all()):
        messages.error(request, "Vous n'avez pas accès à ce projet.")
        return redirect('project_list')
    
    assignments = project.assignments.all()
    return render(request, 'projects/project_detail.html', {
        'project': project,
        'assignments': assignments,
    })

def project_list_view(request):
    try:
        projects = Project.visible_to_user(request.user).order_by('-start_date')
    except AttributeError:
        if request.user.is_superuser:
            projects = Project.objects.all()
        else:
            projects = Project.objects.filter(
                Q(project_manager=request.user) | 
                Q(collaborators=request.user),
                is_active=True
            ).distinct().order_by('-start_date')
    
    # Ajoutez cette ligne pour permettre aux collaborateurs de voir les projets terminés (mais grisés)
    if request.user.role == 'COLLABORATOR':
        projects = Project.objects.filter(
            Q(project_manager=request.user) | 
            Q(collaborators=request.user),
            is_active=True
        ).distinct().order_by('-start_date')
    
    return render(request, 'projects/project_list.html', {
        'projects': projects,
        'today': timezone.now().date()
    })
@login_required
def project_create_view(request):
    if not request.user.is_superuser:
        messages.error(request, "Seul l'administrateur peut créer des projets.")
        return redirect('home')

    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.project_manager = request.user
            project.save()
            form.save_m2m()  # Pour les relations ManyToMany

            # Mise à jour du calendrier des disponibilités
            update_availability_calendar(project)
            
            messages.success(request, 'Projet créé et ajouté au calendrier des disponibilités!')
            return redirect('project_detail', pk=project.pk)
    else:
        form = ProjectForm()

    return render(request, 'projects/project_form.html', {'form': form})
@login_required
def auto_delete_ended_projects(request):
    if not request.user.is_superuser:
        messages.error(request, "Action réservée à l'administrateur")
        return redirect('project_list')
    
    # Supprime les projets terminés depuis plus de 30 jours
    threshold_date = timezone.now().date() - timedelta(days=30)
    ended_projects = Project.objects.filter(
        end_date__lt=threshold_date,
        is_active=True
    )
    
    count = ended_projects.count()
    ended_projects.delete()
    
    messages.success(request, f"{count} projets terminés ont été supprimés automatiquement.")
    return redirect('project_list')
@login_required
def project_update_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    
    if not request.user.is_superuser:
        messages.error(request, "Seul l'administrateur peut modifier les projets.")
        return redirect('project_detail', pk=project.pk)

    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            project = form.save()
            # Mise à jour complète des collaborateurs
            project.collaborators.set(form.cleaned_data['collaborators'])
            messages.success(request, 'Projet mis à jour avec succès!')
            return redirect('project_detail', pk=project.pk)
    else:
        form = ProjectForm(instance=project)

    return render(request, 'projects/project_form.html', {'form': form})

@login_required
def project_detail_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    user = request.user
    
    # Vérifie si le projet est terminé (date de fin dépassée)
    is_project_ended = project.end_date and project.end_date < timezone.now().date()
    
    # Seul l'admin peut accéder aux projets terminés
    if is_project_ended and not user.is_superuser:
        messages.error(request, "Ce projet est terminé. Seul l'administrateur peut y accéder.")
        return redirect('project_list')
    
    # Vérification standard des permissions
    if not (user.is_superuser or 
            user == project.project_manager or
            user in project.collaborators.all()):
        messages.error(request, "Vous n'avez pas accès à ce projet.")
        return redirect('project_list')
    
    # Récupération des assignments et des tâches
    assignments = project.assignments.all()
    tasks = project.tasks.all() if not is_project_ended or user.is_superuser else []
    
    # Séparation des tâches par statut (optionnel)
    tasks_todo = tasks.filter(status=1) if tasks else []  # À faire
    tasks_in_progress = tasks.filter(status=2) if tasks else []  # En cours
    tasks_done = tasks.filter(status=3) if tasks else []  # Terminé

    context = {
        'project': project,
        'assignments': assignments,
        'tasks': tasks,
        'tasks_todo': tasks_todo,
        'tasks_in_progress': tasks_in_progress,
        'tasks_done': tasks_done,
        'is_project_ended': is_project_ended
    }
    
    return render(request, 'projects/project_detail.html', context)
@login_required
def remove_collaborator(request, project_id, user_id):
    project = get_object_or_404(Project, pk=project_id)
    user = get_object_or_404(CustomUser, pk=user_id)
    
    if not (request.user == project.project_manager or request.user.is_superuser):
        return HttpResponseForbidden()
    
    if user in project.collaborators.all():
        project.collaborators.remove(user)
        messages.success(request, f"{user.get_full_name() or user.username} a été retiré des collaborateurs.")
    
    return redirect('project_detail', pk=project_id)
@login_required
def toggle_project_status(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    
    if not request.user.is_superuser and request.user != project.project_manager:
        messages.error(request, "Permission refusée")
        return redirect('project_list')
    
    if project.is_active:
        # Désactivation
        project.end_date = timezone.now().date()
        messages.success(request, f"Projet {project.name} désactivé (invisible aux membres)")
    else:
        # Activation
        project.end_date = None
        messages.success(request, f"Projet {project.name} activé (visible aux membres)")
    
    project.save()
    return redirect('project_list')
@login_required
def project_delete_view(request, pk):
    project = get_object_or_404(Project, pk=pk)
    
    if not (request.user.is_superuser or request.user == project.project_manager):
        messages.error(request, "Vous n'avez pas la permission de supprimer ce projet.")
        return redirect('project_list')
    
    if request.method == 'POST':
        project.delete()
        messages.success(request, 'Projet supprimé avec succès!')
        return redirect('project_list')
    
    return render(request, 'projects/project_confirmdelete.html', {'project': project})
@login_required
def workload_report(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    user = request.user
    today = timezone.now().date()
    
    # Vérification des permissions
    if not (user.is_superuser or user == project.project_manager or user in project.collaborators.all()):
        messages.error(request, "Vous n'avez pas accès à ce rapport.")
        return redirect('project_list')

    # Calcul de la semaine actuelle
    current_week = today.isocalendar()[1]
    
    # Récupération des données de charge de travail
    assignments = Assignment.objects.filter(
        project=project,
        user=user
    ).annotate(
        total_hours=Sum('project__tasks__estimated_hours', filter=Q(project__tasks__assigned_to=user)),
        completed_hours=Sum('project__tasks__estimated_hours', filter=Q(project__tasks__assigned_to=user, project__tasks__status=3))
    )
    
    # Calcul des totaux
    total_hours = sum(a.total_hours or 0 for a in assignments)
    weekly_availability = user.weekly_availability or 40  # Valeur par défaut
    percentage = round(total_hours / weekly_availability * 100) if weekly_availability > 0 else 0
    
    # Ajout du pourcentage de complétion à chaque assignment
    for assignment in assignments:
        assignment.completion_percentage = round(
            (assignment.completed_hours / assignment.total_hours * 100) 
            if assignment.total_hours and assignment.total_hours > 0 
            else 0
        )

    context = {
        'project': project,
        'user': user,
        'current_week': current_week,
        'weekly_availability': weekly_availability,
        'total_hours': total_hours,
        'percentage': percentage,
        'assignments': assignments,
        'week_start': today - timedelta(days=today.weekday()),
        'week_end': today + timedelta(days=6-today.weekday()),
    }
    
    return render(request, 'projects/workload_report.html', context)

@login_required
def add_task(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    
    if not (request.user.is_superuser or request.user == project.project_manager):
        return HttpResponseForbidden()

    if request.method == 'POST':
        collaborator_id = request.POST.get('collaborator')
        task_name = request.POST.get('task_name')
        # Modification ici pour récupérer heures ET minutes
        task_hours = request.POST.get('task_hours')
        task_minutes = request.POST.get('task_minutes', '0')  # Valeur par défaut 0 si non fourni
        deadline_str = request.POST.get('deadline')
        deadline_time_str = request.POST.get('deadline_time', '00:00')  # Nouveau champ temps
        
        try:
            # Conversion de la date et heure
            deadline_date = datetime.strptime(deadline_str, '%Y-%m-%d').date() if deadline_str else None
            deadline_time = datetime.strptime(deadline_time_str, '%H:%M').time() if deadline_time_str else None
            
            # Combiner date et heure si les deux existent
            deadline = datetime.combine(deadline_date, deadline_time) if deadline_date and deadline_time else None
            
            # Validation date/heure
            if deadline and project.end_date and deadline.date() > project.end_date:
                messages.error(request, f"La date sélectionnée ({deadline.date()}) dépasse la fin du projet")
                return redirect('projects:workload_report', project_id=project_id)
            
            # Convertir durée en décimal (ex: 1h30 → 1.5)
            duration = float(task_hours) + float(task_minutes)/60
            
            collaborator = CustomUser.objects.get(pk=collaborator_id, role='COLLABORATOR')
            
            # Vérification conflit de planning
            if deadline and Task.objects.filter(
                assigned_to=collaborator,
                deadline__date=deadline.date()
            ).exists():
                messages.warning(request, f"Attention : tâche existante ce jour-là")
            
            # Création tâche
            Task.objects.create(
                name=task_name,
                estimated_hours=duration,  # Stocké en heures décimales
                project=project,
                assigned_to=collaborator,
                deadline=deadline,  # DateTime complet
                start_time=deadline_time  # Nouveau champ si besoin
            )
            messages.success(request, f'Tâche programmée le {deadline_date} à {deadline_time_str}')
            
        except ValueError as e:
            messages.error(request, 'Format de durée/date invalide')
        except Exception as e:
            messages.error(request, f'Erreur: {str(e)}')
          
    return redirect('projects:workload_report', project_id=project_id)

@login_required
def update_task_status(request, project_id, task_id):
    task = get_object_or_404(Task, pk=task_id, project_id=project_id)
    
    # Autoriser le collaborateur assigné ou le chef de projet
    if not (request.user == task.assigned_to or 
            request.user == task.project.project_manager or
            request.user.is_superuser):
        messages.error(request, "Permission refusée")
        return redirect('projects:workload_report', pk=project_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status and new_status.isdigit():
            task.status = int(new_status)
            task.save()
            
            # Mise à jour du cache si nécessaire
            cache.delete(f'workload_report_{project_id}')
            
            messages.success(request, "Statut de la tâche mis à jour")
    
    return redirect('projects:workload_report', pk=project_id)

@login_required
def delete_task(request, project_id, task_id):
    task = get_object_or_404(Task, pk=task_id, project_id=project_id)
    
    # Vérification des permissions
    if not (request.user.is_superuser or request.user == task.project.project_manager):
        messages.error(request, "Vous n'avez pas la permission de supprimer cette tâche.")
        return redirect('projects:workload_report', project_id=project_id)
    
    if request.method == 'POST':
        task_name = task.name
        task.delete()
        messages.success(request, f'La tâche "{task_name}" a été supprimée avec succès.')
        return redirect('projects:workload_report', project_id=project_id)
    
    return render(request, 'projects/task_confirm_delete.html', {'task': task})
@login_required
def collaborator_detail(request, project_id, user_id):
    project = get_object_or_404(Project, pk=project_id)
    collaborator = get_object_or_404(CustomUser, pk=user_id)
    
    if not (request.user.is_superuser or request.user == project.project_manager):
        return HttpResponseForbidden()
    
    tasks = Task.objects.filter(project=project, assigned_to=collaborator)
    
    return render(request, 'projects/collaborator_detail.html', {
        'project': project,
        'collaborator': collaborator,
        'tasks': tasks
    })

@login_required
def collaborator_tasks(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    tasks = Task.objects.filter(
        project=project,
        assigned_to=request.user
    )
    return render(request, 'projects/collaborator_tasks.html', {
        'project': project,
        'tasks': tasks
    })
@login_required
def my_tasks(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    user = request.user
    
    # Vérification des permissions
    if not (user.is_superuser or 
            user == project.project_manager or 
            user in project.collaborators.all()):
        messages.error(request, f"Vous n'avez pas accès au projet {project.name}.")
        return redirect('project_list')
    
    # Récupération des paramètres GET avec valeurs par défaut
    filters = {
        'status': request.GET.get('status'),
        'sort': request.GET.get('sort', '-deadline')  # Changé de '-due_date' à '-deadline'
    }
    
    # Construction de la requête de base
    tasks = Task.objects.filter(
        project=project,
        assigned_to=user
    ).select_related('project', 'assigned_to')
    
    # Application des filtres
    if filters['status']:
        tasks = tasks.filter(status=filters['status'])
    
    # Tri avec validation du champ de tri
    valid_sort_fields = {'deadline', '-deadline', 'created_at', '-created_at', 'status', '-status'}
    if filters['sort'] in valid_sort_fields:
        tasks = tasks.order_by(filters['sort'])
    
   
    task_stats = tasks.aggregate(
        total=Count('id'),
        completed=Count('id', filter=Q(status=3)),  # 3 = Terminé
        in_progress=Count('id', filter=Q(status=2)),  # 2 = En revue
        not_started=Count('id', filter=Q(status=1)),  # 1 = En cours
        overdue=Count('id', filter=Q(
            deadline__lt=timezone.now().date(),
            status__lt=3  # Pas terminé
        ))
    )
    
    # Préparation du contexte
    context = {
        
        'project': project,
        'tasks': tasks,
        'task_statistics': task_stats,
        'available_filters': {
            'status_choices': Task.STATUS_CHOICES,
            'sort_options': [
                ('-deadline', 'Échéance (proche)'),
                ('deadline', 'Échéance (lointaine)'),
                ('-created_at', 'Récentes en premier'),
                ('created_at', 'Anciennes en premier'),
            ]
        },
        'applied_filters': filters
    }
    
    return render(request, 'projects/my_tasks.html', context)
@login_required
def task_detail(request, project_id, task_id):
    task = get_object_or_404(Task, id=task_id, project_id=project_id)
    project = task.project
    
    # Vérification si le projet est terminé
    if project.is_ended and not request.user.is_superuser:
        messages.error(request, "Ce projet est terminé. Accès aux tâches restreint.")
        return redirect('project_list')
    
    # Vérification standard des permissions
    if not (request.user.is_superuser or 
            request.user == task.assigned_to or
            request.user == project.project_manager):
        messages.error(request, "Vous n'avez pas accès à cette tâche.")
        return redirect('project_list')
    
    return render(request, 'projects/task_detail.html', {
        'task': task,
        'project': project
    })

@login_required
@require_POST
def update_tasks_status(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    
    # Vérification des permissions plus permissive
    if not (request.user == project.project_manager or 
            request.user.is_superuser or
            request.user in project.collaborators.all()):
        messages.error(request, "Permission refusée : vous ne pouvez pas modifier ces tâches")
        return redirect('projects:my_tasks', project_id=project_id)
    
    # Traitement des tâches
    for task in Task.objects.filter(project_id=project_id, assigned_to=request.user):
        task_key = f"task_{task.id}"
        if task_key in request.POST:
            task.status = 3  # Terminé
        else:
            task.status = 1  # À faire
        task.save()
    
    messages.success(request, "Statuts mis à jour avec succès")
    return redirect('projects:my_tasks', project_id=project_id)
def task_detail(request, project_id, task_id):
    task = get_object_or_404(Task, id=task_id, project_id=project_id)
    project = task.project
    
    # Vérification des permissions
    if not (request.user.is_superuser or 
            request.user == task.assigned_to or
            request.user == project.project_manager):
        raise Http404("Vous n'avez pas accès à cette tâche")
    
    # Récupérer tous les projets du collaborateur pour la navigation
    if request.user == task.assigned_to:
        collaborator_projects = request.user.projects_contributed_to.distinct()
    else:
        collaborator_projects = None
    
    return render(request, 'projects/task_detail.html', {
        'task': task,
        'project': project,
        'collaborator_projects': collaborator_projects
    })

@login_required
@require_POST
def update_task_hours(request, project_id, task_id):
    task = get_object_or_404(Task, pk=task_id, project_id=project_id)
    
    if not (request.user == task.assigned_to or 
            request.user == task.project.project_manager or
            request.user.is_superuser):
        return HttpResponseForbidden()

    try:
        actual_hours = float(request.POST.get('actual_hours', 0))
        task.actual_hours = actual_hours
        task.save()
        messages.success(request, "Heures réelles mises à jour")
    except ValueError:
        messages.error(request, "Valeur invalide pour les heures")

    return redirect('projects:task_detail', project_id=project_id, task_id=task_id)

class CalendarView(View):
    template_name = 'projects/calendar.html'

    def get(self, request, *args, **kwargs):
        filter_user_id = request.GET.get('user_id')
        context = self.get_calendar_context(request, filter_user_id)
        return render(request, self.template_name, context)

    def get_calendar_context(self, request, filter_user_id=None):
        """Prepare all calendar context data"""
        # Get current month
        month_param = request.GET.get('month')
        current_date = self.parse_month_param(month_param)
        
        # Get all active projects
        projects = Project.objects.filter(
            Q(project_manager=request.user) | Q(collaborators=request.user),
            is_active=True
        ).distinct()
        
        # Prepare events data
        events = []
        for project in projects:
            # Include project if no filter or user is manager
            if not filter_user_id or str(project.project_manager.id) == filter_user_id:
                events.append({
                    'title': project.name,
                    'start': project.start_date.isoformat(),
                    'end': (project.end_date or project.start_date + timedelta(days=1)).isoformat(),
                    'color': '#4287f5',
                    'url': reverse('project_detail', args=[project.id]),
                    'manager_id': project.project_manager.id,
                    'is_task': False
                })
            
            # Filter tasks if user specified
            tasks = project.tasks.all()
            if filter_user_id:
                tasks = tasks.filter(assigned_to_id=filter_user_id)
                
            for task in tasks:
                if task.deadline:
                    assigned_to = task.assigned_to
                    events.append({
                        'title': task.name,
                        'start': task.deadline.isoformat(),
                        'color': assigned_to.calendar_color if assigned_to else '#f54242',
                        'url': self.get_task_detail_url(task),  # Méthode modifiée ici
                        'user_id': task.assigned_to.id if task.assigned_to else None,
                        'status': task.status,
                        'is_task': True
                    })
        
        # Get all users for filter dropdown
        all_users = CustomUser.objects.filter(
            Q(role='COLLABORATOR') | Q(role='PROJECT_MANAGER'),
            is_active=True
        ).distinct().order_by('first_name', 'last_name')
        
        return {
            'prev_month': self.get_previous_month(current_date),
            'next_month': self.get_next_month(current_date),
            'month_name': current_date.strftime("%B %Y"),
            'events_json': mark_safe(json.dumps(events)),
            'all_users': all_users,
            'selected_user_id': filter_user_id,
            'calendar_html': self.generate_calendar_html(current_date)
        }

    def get_task_detail_url(self, task):
        """Helper method to get task detail URL"""
        try:
            # Essayez d'abord avec le namespace
            return reverse('projects:task_detail', args=[task.project.id, task.id])
        except NoReverseMatch:
            try:
                # Essayez sans namespace
                return reverse('task_detail', args=[task.project.id, task.id])
            except NoReverseMatch:
                # Fallback si l'URL n'est pas configurée
                return f'/projects/{task.project.id}/tasks/{task.id}/'

    # ... (le reste des méthodes reste inchangé) ...

    def parse_month_param(self, month_param):
        """Parse month parameter from URL"""
        if month_param:
            year, month = map(int, month_param.split('-'))
            return datetime(year, month, 1).date()
        return datetime.today().date()

    def get_previous_month(self, date):
        """Get previous month string"""
        first_day = date.replace(day=1)
        return (first_day - timedelta(days=1)).strftime("%Y-%m")

    def get_next_month(self, date):
        """Get next month string"""
        days_in_month = calendar.monthrange(date.year, date.month)[1]
        last_day = date.replace(day=days_in_month)
        return (last_day + timedelta(days=1)).strftime("%Y-%m")

    def generate_calendar_html(self, current_date):
        """Generate HTML calendar table"""
        cal = calendar.Calendar()
        month_days = cal.monthdatescalendar(current_date.year, current_date.month)
        today = datetime.today().date()
        
        rows = []
        for week in month_days:
            cells = []
            for day in week:
                css_classes = []
                if day.month != current_date.month:
                    css_classes.append('text-muted')
                if day == today:
                    css_classes.append('table-primary')
                
                cell_class = ' '.join(css_classes) if css_classes else ''
                cells.append(f'<td class="{cell_class}">{day.day}</td>')
            
            rows.append(f'<tr>{"".join(cells)}</tr>')
        
        return mark_safe(
            '<table class="table table-bordered">'
            '<thead><tr><th>Lun</th><th>Mar</th><th>Mer</th><th>Jeu</th><th>Ven</th><th>Sam</th><th>Dim</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody>'
            '</table>'
        )

# Dans projects/views.py
from django.views import View
from django.shortcuts import render
from django.http import HttpResponseForbidden
from datetime import datetime, timedelta
import calendar
import json
from django.utils.safestring import mark_safe
from django.db.models import Q
from django.urls import reverse
from users.models import CustomUser
from .models import Project, Task
from django.shortcuts import redirect
from django.contrib import messages
from django.utils import timezone
class AvailabilityCalendarView(View):
    """Vue professionnelle pour le calendrier des disponibilités"""
    
    template_name = 'projects/availability_calendar.html'
    DEFAULT_COLORS = ["#00d4df", "#3bc212", "#11d272", '#f5a742', '#c742f5']
    
    def get(self, request, *args, **kwargs):
        """Gère les requêtes GET pour le calendrier"""
        context = self.build_calendar_context(request)
        return render(request, self.template_name, context)
    
    def build_calendar_context(self, request):
        """Construit le contexte complet pour le template"""
        current_date = self.get_current_date(request)
        users = self.get_filtered_users(request)
        
        context = {
            'users': users,
            'selected_user': request.GET.get('user'),
            'events_json': self.get_events_json(request, current_date),
            'month_name': current_date.strftime("%B %Y"),
            'prev_month': self.get_previous_month(current_date),
            'next_month': self.get_next_month(current_date),
            'current_month': current_date.strftime("%Y-%m"),
            'can_filter_users': request.user.is_superuser or request.user.role == 'PROJECT_MANAGER',
            'is_collaborator': request.user.role == 'COLLABORATOR',
            'calendar_html': self.generate_calendar_html(current_date)
        }
        
        return context
    
    def get_current_date(self, request):
        """Parse et valide le paramètre month"""
        month_param = request.GET.get('month')
        if month_param:
            try:
                year, month = map(int, month_param.split('-'))
                return datetime(year, month, 1).date()
            except (ValueError, AttributeError):
                pass
        return timezone.now().date()
    
    def get_filtered_users(self, request):
        """Filtre les utilisateurs selon le rôle de l'utilisateur connecté"""
        if request.user.is_superuser:
            # Admins voient tous les utilisateurs actifs
            users = CustomUser.objects.filter(
                is_active=True,
                )
        elif request.user.role == 'PROJECT_MANAGER':
            # Chefs de projet voient les collaborateurs
            users = CustomUser.objects.filter(
                is_active=True,
                role='COLLABORATOR'
            )
        else:
            # Collaborateurs ne voient que leur propre profil
            users = CustomUser.objects.filter(id=request.user.id)
        
        return users.order_by('first_name', 'last_name')

    def get_events_json(self, request, current_date):
        """Génère les événements du calendrier au format JSON"""
        events = []
        user_filter = request.GET.get('user')
        
        # Pour les collaborateurs: seulement leurs propres tâches/projets
        if request.user.role == 'COLLABORATOR':
            user = request.user
            events.extend(self._build_project_events(user))
            events.extend(self._build_task_events(user))
            events.extend(self._build_availability_events(user, current_date))
        else:
            # Pour admin/chef de projet: tous les événements ou filtrés
            users = self.get_filtered_users(request)
            if user_filter:
                users = users.filter(id=user_filter)
            
            for user in users:
                events.extend(self._build_project_events(user))
                events.extend(self._build_task_events(user))
                events.extend(self._build_availability_events(user, current_date))
        
        return mark_safe(json.dumps(events))
    
    def _build_project_events(self, user):
        """Construit les événements de projet pour un utilisateur"""
        events = []
        projects = Project.objects.filter(
        Q(project_manager=user) | Q(collaborators=user),
        is_active=True
         ).prefetch_related('collaborators')  # Optimisation pour charger les collaborateurs
    
        for project in projects:
           collaborators = project.collaborators.all()
           events.append({
            'title': project.name,
            'start': project.start_date.isoformat(),
            'end': (project.end_date or project.start_date + timedelta(days=1)).isoformat(),
            'color': project.project_manager.calendar_color,
            'url': reverse('project_detail', args=[project.id]),
            'extendedProps': {
                'type': 'project',
                'userId': user.id,
                'manager': project.project_manager.get_full_name(),
                'assigned_users': [{
                    'id': c.id,
                    'name': c.get_full_name() or c.username
                } for c in collaborators],
                'status': 'active' if project.is_active else 'inactive'
            }
        })
    
        return events
    #================ La vue pour les task ================#
    def _build_task_events(self, user):
        """Construit les événements de tâche pour un utilisateur"""
        events = []
        tasks = Task.objects.filter(
            assigned_to=user,
            deadline__isnull=False
        ).select_related('project')
        
        for task in tasks:
            events.append({
                'title': f"{task.project.name}: {task.name}",
                'start': task.deadline.isoformat(),
                'color': user.calendar_color,
                'url': reverse('projects:task_detail', args=[task.project.id, task.id]),  # Avec namespace
                'extendedProps': {
                    'type': 'task',
                    'userId': user.id,
                    'project': task.project.name,
                    'hours': task.estimated_hours,
                    'status': task.get_status_display(),
                    'status_code': task.status
                }
            })
        
        return events
    
    def _build_availability_events(self, user, current_date):
        """Construit les événements de disponibilité (optionnel)"""
        events = []
        # Ici vous pourriez ajouter la logique pour les disponibilités
        return events
    
    def get_previous_month(self, date):
        """Calcule le mois précédent au format YYYY-MM"""
        first_day = date.replace(day=1)
        return (first_day - timedelta(days=1)).strftime("%Y-%m")
    
    def get_next_month(self, date):
        """Calcule le mois suivant au format YYYY-MM"""
        days_in_month = calendar.monthrange(date.year, date.month)[1]
        last_day = date.replace(day=days_in_month)
        return (last_day + timedelta(days=1)).strftime("%Y-%m")
    
    def generate_calendar_html(self, date):
        """Génère un calendrier HTML basique pour le mois donné"""
        cal = calendar.Calendar()
        month_days = cal.monthdatescalendar(date.year, date.month)
        today = timezone.now().date()
        
        rows = []
        for week in month_days:
            cells = []
            for day in week:
                css_classes = []
                if day.month != date.month:
                    css_classes.append('text-muted')
                if day == today:
                    css_classes.append('today')
                
                cell_class = ' '.join(css_classes) if css_classes else ''
                cells.append(f'<td class="{cell_class}">{day.day}</td>')
            
            rows.append(f'<tr>{"".join(cells)}</tr>')
        
        return mark_safe(
            '<table class="table table-bordered calendar-table">'
            '<thead><tr>'
            '<th>Lun</th><th>Mar</th><th>Mer</th>'
            '<th>Jeu</th><th>Ven</th><th>Sam</th><th>Dim</th>'
            '</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody>'
            '</table>'
        )
    
def update_availability_calendar(project):
    """
    Met à jour le calendrier des disponibilités avec un nouveau projet
    """
    from .models import Task, AvailabilityEvent
    
    for collaborator in project.collaborators.all():
        tasks = Task.objects.filter(
            project=project,
            assigned_to=collaborator
        )
        
        for task in tasks:
            if task.deadline:
                # Vérifier si l'événement existe déjà
                if not AvailabilityEvent.objects.filter(task=task).exists():
                    AvailabilityEvent.objects.create(
                        user=collaborator,
                        task=task,
                        start_date=task.deadline,
                        end_date=task.deadline + timedelta(days=1),
                        event_type='task',
                        color=collaborator.calendar_color,
                        hours=task.estimated_hours
                    )


