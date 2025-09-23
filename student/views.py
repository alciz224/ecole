from django.shortcuts import render
from django.views.generic import TemplateView

from app.mixins.role_mixins import StudentRequiredMixin

class StudentDashboard(StudentRequiredMixin, TemplateView):
    template_name = 'student/dashboard.html'
# Create your views here.
