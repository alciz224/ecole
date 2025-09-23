from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from app.mixins.role_mixins import AdminRequiredMixin

from app.models import AcademicYear, Term, Category, CategoryLevel, CategoryTrack

class AcademicYearListView(AdminRequiredMixin, ListView):
    
    headers = ['ID', 'Name', 'Start Year', 'End Year', 'Current']
    fields = ['id', 'name', 'start_year', 'end_year', 'is_current']
    
    model = AcademicYear
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["headers"] = self.headers
        context["fields"] = self.fields 
        return context
    
    context_object_name = 'years'
    template_name = 'system_admin/academic/academic_year/list.html'
