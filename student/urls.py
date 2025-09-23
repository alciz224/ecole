from django.urls import path

from .views import StudentDashboard

app_name = 'student'

urlpatterns = [
    path('dashboard/', StudentDashboard.as_view(), name='dashboard')
]
