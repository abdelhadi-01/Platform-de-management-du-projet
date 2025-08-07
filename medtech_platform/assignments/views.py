from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.db.models import Sum
from django.utils import timezone
from io import BytesIO
import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph

from .models import Assignment
from .forms import AssignmentForm
from projects.models import Project
from users.models import CustomUser

@login_required
def workload_view(request):
    user = request.user
    assignments = Assignment.objects.filter(user=user).select_related('project')
    
    total_hours = assignments.aggregate(total=Sum('weekly_hours'))['total'] or 0
    weekly_availability = getattr(user, 'weekly_availability', 40)
    percentage = (total_hours / weekly_availability * 100) if weekly_availability else 0
    
    context = {
        'user': user,
        'assignments': assignments,
        'total_hours': total_hours,
        'weekly_availability': weekly_availability,
        'percentage': percentage,
    }
    return render(request, 'assignments/workload.html', context)

@login_required
def export_workload_excel(request):
    user = request.user
    assignments = Assignment.objects.filter(user=user)
    total_hours = sum(assignment.weekly_hours for assignment in assignments)
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Plan de charge"
    
    # En-têtes
    ws.append(["Projet", "Rôle", "Heures/semaine"])
    
    # Données
    for assignment in assignments:
        ws.append([
            assignment.project.name,
            assignment.get_role_display(),
            assignment.weekly_hours
        ])
    
    # Totaux
    ws.append([])
    ws.append(["Disponibilité hebdomadaire", user.weekly_availability])
    ws.append(["Charge totale", total_hours])
    ws.append(["Pourcentage", f"{total_hours / user.weekly_availability * 100:.1f}%"])
    
    # Style
    for cell in ws[1]:
        cell.font = openpyxl.styles.Font(bold=True)
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="plan_de_charge_{user.username}.xlsx"'
    wb.save(response)
    return response

@login_required
def export_workload_pdf(request):
    user = request.user
    assignments = Assignment.objects.filter(user=user)
    total_hours = sum(assignment.weekly_hours for assignment in assignments)
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    
    styles = getSampleStyleSheet()
    elements.append(Paragraph(f"Plan de charge - {user.username}", styles['Title']))
    elements.append(Paragraph(f"Disponibilité hebdomadaire: {user.weekly_availability}h", styles['Normal']))
    elements.append(Paragraph(f"Charge totale: {total_hours}h", styles['Normal']))
    
    data = [['Projet', 'Rôle', 'Heures/semaine']]
    for assignment in assignments:
        data.append([
            assignment.project.name,
            assignment.get_role_display(),
            str(assignment.weekly_hours)
        ])
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    elements.append(table)
    doc.build(elements)
    
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="plan_de_charge_{user.username}.pdf"'
    return response

@login_required
def assignment_create_view(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)
    
    if not request.user.role in ['ADMIN', 'PROJECT_MANAGER']:
        messages.error(request, "Permission refusée")
        return redirect('project_detail', pk=project.pk)
    
    if request.method == 'POST':
        form = AssignmentForm(request.POST, project=project)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.project = project
            assignment.save()
            messages.success(request, 'Affectation créée avec succès!')
            return redirect('project_detail', pk=project.pk)
    else:
        form = AssignmentForm(initial={'project': project}, project=project)
    
    return render(request, 'assignments/assignment_form.html', {
        'form': form,
        'project': project,
    })

@login_required
def assignment_update_view(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    project = assignment.project
    
    if request.user != project.project_manager and not request.user.is_superuser:
        messages.error(request, "Permission refusée")
        return redirect('project_detail', pk=project.pk)
    
    if request.method == 'POST':
        form = AssignmentForm(request.POST, instance=assignment, project=project)
        if form.is_valid():
            form.save()
            messages.success(request, 'Affectation mise à jour!')
            return redirect('project_detail', pk=project.pk)
    else:
        form = AssignmentForm(instance=assignment, project=project)
    
    return render(request, 'assignments/assignment_form.html', {
        'form': form,
        'project': project,
    })

@login_required
def assignment_delete_view(request, pk):
    assignment = get_object_or_404(Assignment, pk=pk)
    project = assignment.project
    
    if request.user != project.project_manager and not request.user.is_superuser:
        messages.error(request, "Permission refusée")
        return redirect('project_detail', pk=project.pk)
    
    if request.method == 'POST':
        assignment.delete()
        messages.success(request, 'Affectation supprimée!')
        return redirect('project_detail', pk=project.pk)
    
    return render(request, 'assignments/assignment_confirm_delete.html', {
        'assignment': assignment,
        'project': project,
    })