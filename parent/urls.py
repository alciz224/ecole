from django.urls import path
from .views import ParentDashboard

app_name = 'parent'

urlpatterns = [
    path('dashboard/', ParentDashboard.as_view(), name='dashboard')
]
