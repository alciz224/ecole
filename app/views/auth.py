# views/role_views.py
from datetime import datetime, timezone
from django.views.generic import TemplateView, FormView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django import forms
from app.utils.role_session import RoleSessionManager

from django.shortcuts import redirect
from django.urls import reverse, NoReverseMatch
from django.views import View
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth import authenticate, login, get_user_model
from django.contrib import messages
from django.db import transaction
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.views.generic import DetailView, TemplateView
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse

#from app.models import CustomUser, Student, Teacher, Parent, Admin, SchoolAdmin, School, SchoolYear

User = get_user_model()



# ========AUTH VIEWS ===================
class CustomLoginRegisterView(TemplateView):
    """
    Combined login/register view with Alpine.js toggle
    """
    template_name = 'app/page/auth/login_register.html'
    
    def get(self, request, *args, **kwargs):
        # If user is already authenticated, redirect to dashboard
        if request.user.is_authenticated:
            return redirect('app:dashboard_redirect')
        return super().get(request, *args, **kwargs)
    
    def post(self, request, *args, **kwargs):
        form_type = request.POST.get('form_type')
        
        if form_type == 'login':
            return self.handle_login(request)
        elif form_type == 'register':
            return self.handle_register(request)
        else:
            messages.error(request, 'Formulaire invalide.')
            return self.get(request, *args, **kwargs)
    
    def handle_login(self, request):
        username = request.POST.get('login_username')
        password = request.POST.get('login_password')
        remember_me = request.POST.get('remember_me')
        
        if not username or not password:
            messages.error(request, 'Veuillez remplir tous les champs.')
            return self.get(request)
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            
            # Set session expiry based on remember_me
            if not remember_me:
                request.session.set_expiry(0)  # Expire when browser closes
            
            messages.success(request, f'Bienvenue, {user.username}!')
            return redirect('app:role_selection')
        else:
            messages.error(request, 'Identifiants invalides.')
            return self.get(request)
    
    def handle_register(self, request):
        username = request.POST.get('register_username')
        email = request.POST.get('register_email')
        first_name = request.POST.get('register_first_name', '')
        last_name = request.POST.get('register_last_name', '')
        password = request.POST.get('register_password')
        confirm_password = request.POST.get('register_confirm_password')
        
        # Validation
        errors = self.validate_registration(username, email, password, confirm_password)
        if errors:
            for error in errors:
                messages.error(request, error)
            return self.get(request)
        
        # Create user
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                user.save()
                
                messages.success(request, 'Compte créé avec succès! Vous pouvez maintenant vous connecter.')
                return self.get(request)
                
        except Exception as e:
            messages.error(request, 'Erreur lors de la création du compte. Veuillez réessayer.')
            return self.get(request)
    
    def validate_registration(self, username, email, password, confirm_password):
        errors = []
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            errors.append('Ce nom d\'utilisateur est déjà utilisé.')
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            errors.append('Cet email est déjà utilisé.')
        
        # Validate email format
        try:
            validate_email(email)
        except ValidationError:
            errors.append('Format d\'email invalide.')
        
        # Password validation
        if len(password) < 6:
            errors.append('Le mot de passe doit contenir au moins 6 caractères.')
        
        if password != confirm_password:
            errors.append('Les mots de passe ne correspondent pas.')
        
        return errors

class CustomLoginView(LoginView):
    """
    Custom login view
    """
    template_name = 'base/login_register.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        messages.success(self.request, f'Bienvenue, {self.request.user.username}!')
        return reverse_lazy('app:role_selection')

class CustomLogoutView(LogoutView):
    """
    Custom logout view
    """
    next_page = 'base_ui:home'
    
    def dispatch(self, request, *args, **kwargs):
        # Clear role from session on logout
        from app.utils.role_session import RoleSessionManager
        RoleSessionManager.clear_role(request)
        messages.info(request, 'Vous avez été déconnecté avec succès.')
        return super().dispatch(request, *args, **kwargs)