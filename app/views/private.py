# views/role_views.py
from datetime import datetime, timezone
from django.views.generic import TemplateView, FormView, DetailView
from django.views import View
from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin

from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy, reverse, NoReverseMatch

from django.db import transaction
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse

from app.models import CustomUser, Student, Teacher, Parent, Admin, SchoolAdmin, School, SchoolYear
from app.utils.role_session import RoleSessionManager

User = get_user_model()


class RoleSelectionForm(forms.Form):
    role = forms.ChoiceField(
        choices=[],
        widget=forms.RadioSelect,
        label="Select your role for this session"
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            roles = RoleSessionManager.get_user_roles(self.user)
            role_choices = []
            role_labels = {
                'student': 'Student',
                'teacher': 'Teacher', 
                'admin': 'System Administrator',
                'parent': 'Parent/Guardian',
                'school_admin': 'School Administrator'
            }
            
            for role in roles:
                role_choices.append((role, role_labels.get(role, role.title())))
            
            self.fields['role'].choices = role_choices

class RoleSelectionView(LoginRequiredMixin, FormView):
    template_name = 'app/page/role_selection.html'
    form_class = RoleSelectionForm
    success_url = reverse_lazy('app:dashboard_redirect')
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        role = form.cleaned_data['role']
        RoleSessionManager.set_role(self.request, role)
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['available_roles'] = RoleSessionManager.get_user_roles(self.request.user)
        print("available_roles: ", context['available_roles'])
        return context

# Simple role switching view

class SwitchRoleView(LoginRequiredMixin, View):
    def post(self, request):
        role = request.POST.get('role')
        if RoleSessionManager.set_role(request, role):
            return JsonResponse({'success': True})
        return JsonResponse({'success': False, 'error': 'Invalid role'})


class DashboardRedirectView(LoginRequiredMixin, View):
    """
    Redirects users to their appropriate dashboard based on session role.
    If no role is set, redirects to role selection page.
    """
    
    def get(self, request, *args, **kwargs):
        # Check if user has a role set in session
        current_role = RoleSessionManager.get_role(request)
        
        # If no role is set, redirect to role selection
        if not current_role:
            return redirect('app:role_selection')
        
        # Redirect to appropriate dashboard based on role
        dashboard_url = self.get_dashboard_url_for_role(current_role)
        return redirect(dashboard_url)
    
    def get_dashboard_url_for_role(self, role):
        """Return dashboard URL based on role"""
        role_dashboard_map = {
            'student': 'student:dashboard',
            'teacher': 'teacher:dashboard',
            'parent': 'parent:dashboard',
            'school_admin': 'school_admin:dashboard',
            'admin': 'system_admin:dashboard',
        }
        
        dashboard_url_name = role_dashboard_map.get(role)
        print('url name: ', dashboard_url_name)
        if dashboard_url_name:
            try:
                print('try block reached')
                return reverse(dashboard_url_name)
            except NoReverseMatch:
                pass
        
        # Fallback URLs
        fallback_urls = [
            'app:home',  # Main home page
            '/',  # Root URL
        ]
        
        for url_name in fallback_urls:
            try:
                if url_name == '/':
                    return '/'
                return reverse(url_name)
            except NoReverseMatch:
                continue
        
        # Ultimate fallback
        return '/'




class UserProfileManagementView(LoginRequiredMixin, DetailView):
    """
    Comprehensive user profile management view
    Shows all existing profiles and allows creating/associating new ones
    """
    model = CustomUser
    template_name = 'base/profile_management.html'
    context_object_name = 'user_profile'
    pk_url_kwarg = 'user_id'
    

    # Add this method to UserProfileManagementView class

    def post(self, request, *args, **kwargs):
        """Handle profile deletion and other POST actions"""
        action = request.POST.get('action')
        profile_type = request.POST.get('profile_type')
        user_id = self.kwargs.get('user_id')
    
        if action == 'delete_profile':
            return self.delete_profile(request, user_id, profile_type)
        elif action == 'deactivate_profile':
            return self.deactivate_profile(request, user_id, profile_type)
        else:
            messages.error(request, "Action non reconnue")
            return redirect('app:profile_management', user_id=user_id)

    def delete_profile(self, request, user_id, profile_type):
        """Delete a specific profile"""
        user = get_object_or_404(CustomUser, id=user_id)
    
        try:
            with transaction.atomic():
                if profile_type == 'student' and hasattr(user, 'student_profile'):
                    user.student_profile.delete()
                elif profile_type == 'teacher' and hasattr(user, 'teacher_profile'):
                    user.teacher_profile.delete()
                elif profile_type == 'parent' and hasattr(user, 'parent_profile'):
                    user.parent_profile.delete()
                elif profile_type == 'admin' and hasattr(user, 'admin_profile'):
                    user.admin_profile.delete()
                elif profile_type == 'school_admin':
                # For school admin, we might want to delete a specific one
                    school_admin_id = request.POST.get('school_admin_id')
                    if school_admin_id:
                        school_admin = get_object_or_404(SchoolAdmin, id=school_admin_id, user=user)
                        school_admin.delete()
                    else:
                    # Delete all school admin profiles
                        if hasattr(user, 'school_admin_profiles'):
                            user.school_admin_profiles.all().delete()
            
                messages.success(request, f"Profil {self.get_profile_display_name(profile_type)} supprimé avec succès!")
            
        except Exception as e:
            messages.error(request, f"Erreur lors de la suppression du profil: {str(e)}")
    
        return redirect('base_ui:profile_management', user_id=user_id)

    def deactivate_profile(self, request, user_id, profile_type):
        """Deactivate a specific profile instead of deleting"""
        user = get_object_or_404(CustomUser, id=user_id)
    
        try:
            if profile_type == 'student' and hasattr(user, 'student_profile'):
                user.student_profile.is_active = False
                user.student_profile.save()
            elif profile_type == 'teacher' and hasattr(user, 'teacher_profile'):
                user.teacher_profile.is_active = False
                user.teacher_profile.save()
            elif profile_type == 'parent' and hasattr(user, 'parent_profile'):
                user.parent_profile.is_active = False
                user.parent_profile.save()
            elif profile_type == 'admin' and hasattr(user, 'admin_profile'):
                user.admin_profile.is_active = False
                user.admin_profile.save()
            elif profile_type == 'school_admin':
                school_admin_id = request.POST.get('school_admin_id')
                if school_admin_id:
                    school_admin = get_object_or_404(SchoolAdmin, id=school_admin_id, user=user)
                    school_admin.is_active = False
                    school_admin.save()
                else:
                    if hasattr(user, 'school_admin_profiles'):
                        user.school_admin_profiles.update(is_active=False)
        
            messages.success(request, f"Profil {self.get_profile_display_name(profile_type)} désactivé avec succès!")
        
        except Exception as e:
            messages.error(request, f"Erreur lors de la désactivation du profil: {str(e)}")
    
        return redirect('base_ui:profile_management', user_id=user_id)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        
        # Get all existing profiles
        context['existing_profiles'] = self.get_existing_profiles(user)
        
        # Get available profile types that can be created
        context['available_profiles'] = self.get_available_profiles(user)
        
        # Get system statistics for this user
        context['profile_statistics'] = self.get_profile_statistics(user)
        
        return context
    
    def get_existing_profiles(self, user):
        """Get all existing profiles for the user"""
        profiles = {}
        
        # Student profile
        try:
            profiles['student'] = {
                'object': user.student_profile,
                'type': 'student',
                'name': 'Profil Étudiant',
                'icon': 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z',
                'color': 'primary',
                'fields': self.get_student_profile_fields(user.student_profile) if hasattr(user, 'student_profile') and user.student_profile else [],
                'can_edit': True,
                'can_delete': True
            }
        except (Student.DoesNotExist, AttributeError):
            profiles['student'] = None
        
        # Teacher profile
        try:
            profiles['teacher'] = {
                'object': user.teacher_profile,
                'type': 'teacher',
                'name': 'Profil Enseignant',
                'icon': 'M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253',
                'color': 'secondary',
                'fields': self.get_teacher_profile_fields(user.teacher_profile) if hasattr(user, 'teacher_profile') and user.teacher_profile else [],
                'can_edit': True,
                'can_delete': True
            }
        except (Teacher.DoesNotExist, AttributeError):
            profiles['teacher'] = None
        
        # Parent profile
        try:
            profiles['parent'] = {
                'object': user.parent_profile,
                'type': 'parent',
                'name': 'Profil Parent',
                'icon': 'M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z',
                'color': 'accent',
                'fields': self.get_parent_profile_fields(user.parent_profile) if hasattr(user, 'parent_profile') and user.parent_profile else [],
                'can_edit': True,
                'can_delete': True
            }
        except (Parent.DoesNotExist, AttributeError):
            profiles['parent'] = None
        
        # Admin profile
        try:
            profiles['admin'] = {
                'object': user.admin_profile,
                'type': 'admin',
                'name': 'Profil Administrateur Système',
                'icon': 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z',
                'color': 'purple',
                'fields': self.get_admin_profile_fields(user.admin_profile) if hasattr(user, 'admin_profile') and user.admin_profile else [],
                'can_edit': True,
                'can_delete': True
            }
        except (Admin.DoesNotExist, AttributeError):
            profiles['admin'] = None
        
        # School Admin profiles
        try:
            school_admin_profiles = user.school_admin_profiles.all()
            profiles['school_admin'] = {
                'objects': list(school_admin_profiles),
                'type': 'school_admin',
                'name': 'Profils Administrateur École',
                'icon': 'M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4',
                'color': 'indigo',
                'fields': self.get_school_admin_profile_fields(school_admin_profiles) if school_admin_profiles.exists() else [],
                'can_edit': True,
                'can_delete': True,
                'multiple': True
            }
        except (SchoolAdmin.DoesNotExist, AttributeError):
            profiles['school_admin'] = None
        
        return profiles
    
    def get_available_profiles(self, user):
        """Get profile types that can still be created for this user"""
        available = []
        
        # Check which profiles don't exist yet
        if not hasattr(user, 'student_profile') or not user.student_profile:
            available.append({
                'type': 'student',
                'name': 'Créer un profil Étudiant',
                'icon': 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z',
                'color': 'primary',
                'description': 'Associer cet utilisateur à un profil d\'étudiant'
            })
        
        if not hasattr(user, 'teacher_profile') or not user.teacher_profile:
            available.append({
                'type': 'teacher',
                'name': 'Créer un profil Enseignant',
                'icon': 'M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253',
                'color': 'secondary',
                'description': 'Associer cet utilisateur à un profil d\'enseignant'
            })
        
        if not hasattr(user, 'parent_profile') or not user.parent_profile:
            available.append({
                'type': 'parent',
                'name': 'Créer un profil Parent',
                'icon': 'M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z',
                'color': 'accent',
                'description': 'Associer cet utilisateur à un profil de parent'
            })
        
        if not hasattr(user, 'admin_profile') or not user.admin_profile:
            available.append({
                'type': 'admin',
                'name': 'Créer un profil Administrateur',
                'icon': 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z',
                'color': 'purple',
                'description': 'Associer cet utilisateur à un profil d\'administrateur système'
            })
        
        # School Admin can always have multiple profiles
        available.append({
            'type': 'school_admin',
            'name': 'Créer un profil Administrateur École',
            'icon': 'M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4',
            'color': 'indigo',
            'description': 'Associer cet utilisateur à un ou plusieurs profils d\'administrateur d\'école'
        })
        
        return available
    
    def get_profile_statistics(self, user):
        """Get statistics about user's profiles"""
        existing_count = 0
        total_possible = 5  # student, teacher, parent, admin, school_admin (multiple allowed)
        
        if hasattr(user, 'student_profile') and user.student_profile:
            existing_count += 1
        if hasattr(user, 'teacher_profile') and user.teacher_profile:
            existing_count += 1
        if hasattr(user, 'parent_profile') and user.parent_profile:
            existing_count += 1
        if hasattr(user, 'admin_profile') and user.admin_profile:
            existing_count += 1
        if hasattr(user, 'school_admin_profiles') and user.school_admin_profiles.exists():
            existing_count += 1  # Count school admin as 1 even if multiple
        
        completion_percentage = (existing_count / total_possible) * 100 if total_possible > 0 else 0
        
        return {
            'existing_count': existing_count,
            'total_possible': total_possible,
            'completion_percentage': round(completion_percentage, 1),
            'missing_profiles': total_possible - existing_count
        }
    
    # Helper methods to get profile-specific fields for display
    def get_student_profile_fields(self, student_profile):
        if not student_profile:
            return []
        return [
            {'label': 'Numéro d\'inscription', 'value': getattr(student_profile, 'enrollment_number', 'Non défini')},
            {'label': 'Date de naissance', 'value': student_profile.date_of_birth.strftime('%d/%m/%Y') if student_profile.date_of_birth else 'Non définie'},
            {'label': 'Genre', 'value': dict(Student.GENDER_CHOICES).get(student_profile.gender, 'Non défini') if hasattr(student_profile, 'gender') else 'Non défini'},
            {'label': 'Statut', 'value': 'Actif' if student_profile.is_active else 'Inactif'},
        ]
    
    def get_teacher_profile_fields(self, teacher_profile):
        if not teacher_profile:
            return []
        return [
            {'label': 'Numéro d\'employé', 'value': getattr(teacher_profile, 'employee_number', 'Non défini')},
            {'label': 'Date d\'embauche', 'value': teacher_profile.hire_date.strftime('%d/%m/%Y') if teacher_profile.hire_date else 'Non définie'},
            {'label': 'Statut', 'value': 'Actif' if teacher_profile.is_active else 'Inactif'},
        ]
    
    def get_parent_profile_fields(self, parent_profile):
        if not parent_profile:
            return []
        return [
            {'label': 'Numéro de téléphone', 'value': getattr(parent_profile, 'phone_number', 'Non défini')},
            {'label': 'Adresse', 'value': getattr(parent_profile, 'address', 'Non définie')},
            {'label': 'Statut', 'value': 'Actif' if parent_profile.is_active else 'Inactif'},
        ]
    
    def get_admin_profile_fields(self, admin_profile):
        if not admin_profile:
            return []
        return [
            {'label': 'Statut', 'value': 'Actif' if admin_profile.is_active else 'Inactif'},
            {'label': 'Date de création', 'value': admin_profile.created_at.strftime('%d/%m/%Y %H:%M') if hasattr(admin_profile, 'created_at') else 'Inconnue'},
        ]
    
    def get_school_admin_profile_fields(self, school_admin_profiles):
        if not school_admin_profiles:
            return []
        fields = []
        for profile in school_admin_profiles:
            fields.extend([
                {'label': 'École', 'value': profile.school.school_name if hasattr(profile, 'school') and profile.school else 'Non définie'},
                {'label': 'Année scolaire', 'value': profile.school_year.name if hasattr(profile, 'school_year') and profile.school_year else 'Non définie'},
                {'label': 'Statut', 'value': 'Actif' if profile.is_active else 'Inactif'},
            ])
        return fields

# interface/system_admin_ui/views/profile_views.py

class CreateProfileView(LoginRequiredMixin, TemplateView):
    """
    View to create/associate new profiles for users
    """
    template_name = 'base/create_profile.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_id = self.kwargs.get('user_id')
        profile_type = self.kwargs.get('profile_type')
        
        context['user'] = get_object_or_404(CustomUser, id=user_id)
        context['profile_type'] = profile_type
        context['profile_config'] = self.get_profile_configuration(profile_type)
        
        return context
    
    def post(self, request, *args, **kwargs):
        """Handle profile creation POST request"""
        profile_type = self.kwargs.get('profile_type')
        user_id = self.kwargs.get('user_id')
        
        user = get_object_or_404(CustomUser, id=user_id)
        
        try:
            with transaction.atomic():
                if profile_type == 'student':
                    self.create_student_profile(user, request.POST)
                elif profile_type == 'teacher':
                    self.create_teacher_profile(user, request.POST)
                elif profile_type == 'parent':
                    self.create_parent_profile(user, request.POST)
                elif profile_type == 'admin':
                    self.create_admin_profile(user)
                elif profile_type == 'school_admin':
                    # This would redirect to a more complex assignment form
                    messages.info(request, "Veuillez assigner cet administrateur à une école et une année scolaire.")
                    return redirect('base_ui:assign_school_admin', user_id=user_id)
                
                messages.success(request, f"Profil {self.get_profile_display_name(profile_type)} créé avec succès!")
                return redirect('base_ui:profile_management', user_id=user_id)
                
        except ValidationError as e:
            messages.error(request, f"Erreur lors de la création du profil: {str(e)}")
            return self.get(request, *args, **kwargs)
        except Exception as e:
            messages.error(request, f"Erreur inattendue lors de la création du profil: {str(e)}")
            return self.get(request, *args, **kwargs)
    
    def get_profile_configuration(self, profile_type):
        """Get configuration for different profile types"""
        configurations = {
            'student': {
                'name': 'Profil Étudiant',
                'icon': 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z',
                'color': 'primary',
                'fields': [
                    {'name': 'enrollment_number', 'label': 'Numéro d\'inscription', 'type': 'text', 'required': True},
                    {'name': 'date_of_birth', 'label': 'Date de naissance', 'type': 'date', 'required': True},
                    {'name': 'gender', 'label': 'Genre', 'type': 'select', 'options': Student.GENDER_CHOICES if hasattr(Student, 'GENDER_CHOICES') else [('M', 'Masculin'), ('F', 'Féminin')]},
                    {'name': 'photo', 'label': 'Photo (URL)', 'type': 'url', 'required': False},
                ]
            },
            'teacher': {
                'name': 'Profil Enseignant',
                'icon': 'M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253',
                'color': 'secondary',
                'fields': [
                    {'name': 'employee_number', 'label': 'Numéro d\'employé', 'type': 'text', 'required': True},
                    {'name': 'hire_date', 'label': 'Date d\'embauche', 'type': 'date', 'required': True},
                    {'name': 'photo', 'label': 'Photo (URL)', 'type': 'url', 'required': False},
                    {'name': 'teacher_profile_qr', 'label': 'QR Code Profil', 'type': 'text', 'required': False},
                ]
            },
            'parent': {
                'name': 'Profil Parent',
                'icon': 'M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z',
                'color': 'accent',
                'fields': [
                    {'name': 'phone_number', 'label': 'Numéro de téléphone', 'type': 'tel', 'required': True},
                    {'name': 'address', 'label': 'Adresse', 'type': 'textarea', 'required': False},
                ]
            },
            'admin': {
                'name': 'Profil Administrateur Système',
                'icon': 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z',
                'color': 'purple',
                'fields': [
                    # Admin profile typically has fewer configurable fields
                ]
            },
            'school_admin': {
                'name': 'Profil Administrateur École',
                'icon': 'M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4',
                'color': 'indigo',
                'fields': [
                    # This would require school and school year selection
                    # Would be handled in a separate assignment view
                ]
            }
        }
        return configurations.get(profile_type, {})
    
    def create_student_profile(self, user, data):
        """Create student profile with validation"""
        from app.models import Student
        
        # Validate required fields
        enrollment_number = data.get('enrollment_number')
        date_of_birth_str = data.get('date_of_birth')
        gender = data.get('gender', 'M')
        
        if not enrollment_number:
            raise ValidationError("Le numéro d'inscription est requis")
        
        if not date_of_birth_str:
            raise ValidationError("La date de naissance est requise")
     
        try:
            date_of_birth = datetime.strptime(date_of_birth_str, '%Y-%m-%d').date()
        except ValueError:
            raise ValidationError("Format de date invalide")

        # Age validation
        # age = (datetime. - date_of_birth).days // 365
        # if age < 5 or age > 25:
            raise ValidationError("L'âge doit être entre 5 et 25 ans")
        
        # Check if student profile already exists
        if hasattr(user, 'student_profile') and user.student_profile:
            raise ValidationError("Un profil étudiant existe déjà pour cet utilisateur")
        
        # Create student profile
        student = Student.objects.create(
            user=user,
            enrollment_number=enrollment_number,
            date_of_birth=date_of_birth,
            gender=gender,
            photo=data.get('photo'),
            is_active=True
        )
        
        return student

    def create_teacher_profile(self, user, data):
        """Create teacher profile with validation"""
        from app.models import Teacher
        
        # Validate required fields
        employee_number = data.get('employee_number')
        hire_date_str = data.get('hire_date')
        
        if not employee_number:
            raise ValidationError("Le numéro d'employé est requis")
        
        if not hire_date_str:
            raise ValidationError("La date d'embauche est requise")
        
        try:
            hire_date = datetime.strptime(hire_date_str, '%Y-%m-%d').date()
        except ValueError:
            raise ValidationError("Format de date invalide")
        
        # Check if teacher profile already exists
        if hasattr(user, 'teacher_profile') and user.teacher_profile:
            raise ValidationError("Un profil enseignant existe déjà pour cet utilisateur")
        
        # Create teacher profile
        teacher = Teacher.objects.create(
            user=user,
            employee_number=employee_number,
            hire_date=hire_date,
            photo=data.get('photo'),
            teacher_profile_qr=data.get('teacher_profile_qr'),
            is_active=True
        )
        
        return teacher

    def create_parent_profile(self, user, data):
        """Create parent profile with validation"""
        from app.models import Parent
        
        # Validate required fields
        phone_number = data.get('phone_number')
        
        if not phone_number:
            raise ValidationError("Le numéro de téléphone est requis")
        
        # Check if parent profile already exists
        if hasattr(user, 'parent_profile') and user.parent_profile:
            raise ValidationError("Un profil parent existe déjà pour cet utilisateur")
        
        # Create parent profile
        parent = Parent.objects.create(
            user=user,
            phone_number=phone_number,
            address=data.get('address', ''),
            is_active=True
        )
        
        return parent

    def create_admin_profile(self, user):
        """Create admin profile"""
        from app.models import Admin
        
        # Check if admin profile already exists
        if hasattr(user, 'admin_profile') and user.admin_profile:
            raise ValidationError("Un profil administrateur existe déjà pour cet utilisateur")
        
        # Create admin profile
        admin = Admin.objects.create(
            user=user,
            is_active=True
        )
        
        return admin

    def get_profile_display_name(self, profile_type):
        """Get display name for profile type"""
        names = {
            'student': 'étudiant',
            'teacher': 'enseignant',
            'parent': 'parent',
            'admin': 'administrateur système',
            'school_admin': 'administrateur école'
        }
        return names.get(profile_type, profile_type)


class AssignSchoolAdminView(LoginRequiredMixin, TemplateView):
    """
    View to assign a user as school administrator to specific schools and academic years
    """
    template_name = 'base/assign_school_admin.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_id = self.kwargs.get('user_id')
 
        context['user'] = get_object_or_404(CustomUser, id=user_id)
        context['schools'] = School.objects.filter(is_active=True).order_by('school_name')
        context['academic_years'] = SchoolYear.objects.filter(is_active=True).order_by('-id')
        context['existing_assignments'] = SchoolAdmin.objects.filter(user_id=user_id).select_related('school', 'school_year')
        
        return context
    
    def post(self, request, *args, **kwargs):
        """Handle school admin assignment"""
        user_id = self.kwargs.get('user_id')
        user = get_object_or_404(CustomUser, id=user_id)
        
        try:
            school_id = request.POST.get('school')
            school_year_id = request.POST.get('school_year')
            is_active = request.POST.get('is_active', 'on') == 'on'
            
            # Validate required fields
            if not school_id:
                messages.error(request, "Veuillez sélectionner une école.")
                return self.get(request, *args, **kwargs)
            
            if not school_year_id:
                messages.error(request, "Veuillez sélectionner une année scolaire.")
                return self.get(request, *args, **kwargs)
            
            school = get_object_or_404(School, id=school_id, is_active=True)
            school_year = get_object_or_404(SchoolYear, id=school_year_id, is_active=True)
            
            # Check if assignment already exists
            existing_assignment = SchoolAdmin.objects.filter(
                user=user,
                school=school,
                school_year=school_year
            ).first()
            
            if existing_assignment:
                messages.warning(request, f"Cet utilisateur est déjà assigné à {school.school_name} pour l'année {school_year.academic_year.name}.")
                return self.get(request, *args, **kwargs)
            
            # Create school admin assignment
            school_admin = SchoolAdmin.objects.create(
                user=user,
                school=school,
                school_year=school_year,
                is_active=is_active,
                created_by=request.user  # Track who made the assignment
            )
            
            messages.success(request, f"Utilisateur assigné avec succès à {school.school_name} pour l'année {school_year.academic_year.name}!")
            return redirect('base_ui:profile_management', user_id=user_id)
            
        except Exception as e:
            messages.error(request, f"Erreur lors de l'assignation: {str(e)}")
            return self.get(request, *args, **kwargs)

class ManageSchoolAdminAssignmentView(LoginRequiredMixin, TemplateView):
    """
    View to manage (edit/delete) existing school admin assignments
    """
    template_name = 'base/manage_school_admin.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        assignment_id = self.kwargs.get('assignment_id')
        
        assignment = get_object_or_404(
            SchoolAdmin.objects.select_related('user', 'school', 'school_year'), 
            id=assignment_id
        )
        
        context['assignment'] = assignment
        context['schools'] = School.objects.filter(is_active=True).order_by('school_name')
        context['academic_years'] = SchoolYear.objects.filter(is_active=True).order_by('-id')
        
        return context
    
    def post(self, request, *args, **kwargs):
        """Handle assignment update or deletion"""
        assignment_id = self.kwargs.get('assignment_id')
        action = request.POST.get('action', 'update')
        
        assignment = get_object_or_404(SchoolAdmin, id=assignment_id)
        user_id = assignment.user.id
        
        try:
            if action == 'delete':
                assignment.delete()
                messages.success(request, "Assignation supprimée avec succès!")
                return redirect('app:profile_management', user_id=user_id)
            
            elif action == 'update':
                school_id = request.POST.get('school')
                school_year_id = request.POST.get('school_year')
                is_active = request.POST.get('is_active', 'off') == 'on'
                
                # Validate required fields
                if not school_id:
                    messages.error(request, "Veuillez sélectionner une école.")
                    return self.get(request, *args, **kwargs)
                
                if not school_year_id:
                    messages.error(request, "Veuillez sélectionner une année scolaire.")
                    return self.get(request, *args, **kwargs)
                
                school = get_object_or_404(School, id=school_id, is_active=True)
                school_year = get_object_or_404(SchoolYear, id=school_year_id, is_active=True)
                
                # Update assignment
                assignment.school = school
                assignment.school_year = school_year
                assignment.is_active = is_active
                assignment.updated_by = request.user
                assignment.save()
                
                messages.success(request, "Assignation mise à jour avec succès!")
                return redirect('app:profile_management', user_id=user_id)
            
            else:
                messages.error(request, "Action non reconnue.")
                return self.get(request, *args, **kwargs)
                
        except Exception as e:
            messages.error(request, f"Erreur lors de la mise à jour: {str(e)}")
            return self.get(request, *args, **kwargs)
