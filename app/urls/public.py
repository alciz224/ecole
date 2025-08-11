from django.urls import path
from app.views.public import HomeView

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
]