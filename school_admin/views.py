from django.shortcuts import render
from django.views.generic import TemplateView
from app.mixins.role_mixins import SchoolAdminRequiredMixin
# Create your views here.

class SchoolAdminDashboard(SchoolAdminRequiredMixin, TemplateView):
    template_name = 'school_admin/dashboard.html'