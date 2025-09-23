from django.urls import path
from .views import AcademicYearListView

urlpatterns = [
    path('academic-years/', AcademicYearListView.as_view(), name='academic_years')
]