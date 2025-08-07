from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Assignment

class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'project', 'role', 'weekly_hours', 'is_active')
    list_filter = ('role', 'project', 'user')
    search_fields = ('user__username', 'project__name')

admin.site.register(Assignment, AssignmentAdmin)