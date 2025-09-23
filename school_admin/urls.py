from django.urls import path
from .views import SchoolAdminDashboard

app_name = 'school_admin'

urlpatterns = [
    path('dashboard/', SchoolAdminDashboard.as_view(), name='dashboard')
]
