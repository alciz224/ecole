from django.shortcuts import render
from django.views.generic import TemplateView
from app.mixins.role_mixins import AdminRequiredMixin
# Create your views here.

class AdminDashboard(AdminRequiredMixin, TemplateView):
    template_name = "system_admin/dashboard.html"