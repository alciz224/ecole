from django.shortcuts import render
from django.views.generic import TemplateView
from app.mixins.role_mixins import TeacherRequiredMixin
# Create your views here.

class TeacherDashboardView(TeacherRequiredMixin, TemplateView):
    template_name = 'teacher/dashboard.html'