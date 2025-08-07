from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser
from .forms import UserRegistrationForm
from django.utils.html import format_html

class CustomUserAdmin(UserAdmin):
    add_form = UserRegistrationForm
    model = CustomUser
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 
                    'weekly_availability', 'calendar_color_preview')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    list_editable = ('weekly_availability',)  # Permet d'éditer directement depuis la liste
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Informations personnelles', {
            'fields': ('first_name', 'last_name', 'email', 
                       'weekly_availability', 'calendar_color')
        }),
        ('Rôles et permissions', {
            'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 
                      'groups', 'user_permissions'),
        }),
        ('Dates importantes', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'first_name', 'last_name', 
                      'weekly_availability', 'calendar_color',
                      'password1', 'password2', 'role', 'is_staff', 'is_superuser'),
        }),
    )
    
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('username',)
    filter_horizontal = ('groups', 'user_permissions',)
    
    def calendar_color_preview(self, obj):
        if obj.calendar_color:
            return format_html(
                '<span style="display: inline-block; width: 20px; height: 20px; background-color: {};"></span> {}',
                obj.calendar_color,
                obj.calendar_color
            )
        return "-"
    calendar_color_preview.short_description = 'Couleur calendrier'

admin.site.register(CustomUser, CustomUserAdmin)