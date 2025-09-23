from django.urls import path
from django.contrib.auth import views as auth_views
from app.views.public import HomeView

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
]