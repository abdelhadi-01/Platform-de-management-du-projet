from django.urls import path
from . import views
from .views import CalendarView
from .views import AvailabilityCalendarView
from .views import add_task


app_name = 'projects'

urlpatterns = [
    # Base project URLs
    path('', views.project_list_view, name='project_list'),
    path('create/', views.project_create_view, name='project_create'),
    path('<int:pk>/', views.project_detail_view, name='project_detail'),
    path('<int:pk>/update/', views.project_update_view, name='project_update'),
    path('<int:pk>/delete/', views.project_update_view, name='project_delete'),
    
    # Collaborator URLs
    path('<int:project_id>/collaborators/<int:user_id>/remove/', 
         views.remove_collaborator, 
         name='remove_collaborator'),
    
    # Project status
    path('<int:project_id>/toggle-status/', 
         views.toggle_project_status, 
         name='toggle_project_status'),
    
    # Workload and tasks URLs
    path('<int:project_id>/workload/', 
         views.workload_report, 
         name='workload_report'),
   
    # Task management URLs
    path('<int:project_id>/tasks/add/', 
         views.add_task, 
         name='add_task'),  # URL corrigée
    path('<int:project_id>/tasks/<int:task_id>/update/', 
         views.update_task_status, 
         name='update_task_status'),
    path('<int:project_id>/tasks/<int:task_id>/delete/', 
         views.delete_task, 
         name='delete_task'),
    path('<int:project_id>/tasks/<int:task_id>/update-hours/',
         views.update_task_hours,
         name='update_task_hours'),
    path('<int:project_id>/collaborator/<int:user_id>/', 
         views.collaborator_detail, 
         name='collab_detail'),
    path('<int:project_id>/my-tasks/', 
         views.my_tasks, 
         name='my_tasks'),
    path('<int:project_id>/tasks/<int:task_id>/', 
         views.task_detail, 
         name='task_detail'),
    path('<int:project_id>/update-tasks/', 
         views.update_tasks_status, 
         name='update_tasks_status'),
             path('projects/<int:project_id>/collaborators/<int:user_id>/', 
         views.collaborator_detail, 
         name='collaborator_detail'),
          path('projects/<int:project_id>/tasks/<int:task_id>/update-status/',
         views.update_task_status,
         name='update_task_status'),
         path('projects/<int:project_id>/tasks/<int:task_id>/', 
     views.task_detail, 
     name='task_detail'),
    path('calendar/', CalendarView.as_view(), name='project_calendar'),
    
      path('availability/', AvailabilityCalendarView.as_view(), name='availability_calendar'),
      # urls.py
path('projects/auto-delete/', views.auto_delete_ended_projects, name='auto_delete_projects'),
  path('project/<int:project_id>/add-task/', add_task, name='add_task'),
  path('<int:project_id>/tasks/<int:task_id>/', views.task_detail, name='task_detail'),
    path('admin/ended-projects/', views.admin_ended_projects, name='admin_ended_projects'),
    
    
]