from django.urls import path
from .academic_urls import urlpatterns as academic_url_patterns
from .views import AdminDashboard

app_name = 'system_admin'

urlpatterns = [
    path('dashboard/', AdminDashboard.as_view(), name='dashboard'),
    *academic_url_patterns
]
