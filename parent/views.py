from django.shortcuts import render
from django.views.generic import TemplateView
from app.mixins.role_mixins import ParentRequiredMixin
# Create your views here.

class ParentDashboard(ParentRequiredMixin, TemplateView):
    template_name = 'parent/dashboard.html'