# utils/role_session.py
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages
from django.core.exceptions import PermissionDenied

class RoleSessionManager:
    """Manages user roles in session"""
    
    ROLE_SESSION_KEY = 'current_role'
    
    @classmethod
    def set_role(cls, request, role):
        """Set current role in session"""
        if role in ['student', 'teacher', 'admin', 'parent', 'school_admin']:
            request.session[cls.ROLE_SESSION_KEY] = role
            return True
        return False
    
    @classmethod
    def get_role(cls, request):
        """Get current role from session"""
        return request.session.get(cls.ROLE_SESSION_KEY)
    
    @classmethod
    def clear_role(cls, request):
        """Clear current role from session"""
        if cls.ROLE_SESSION_KEY in request.session:
            del request.session[cls.ROLE_SESSION_KEY]
    
    @classmethod
    def get_user_roles(cls, user):
        """Get all available roles for a user"""
        roles = []
        
        # Check which profiles user has
        if hasattr(user, 'student_profile') and user.student_profile:
            roles.append('student')
        if hasattr(user, 'teacher_profile') and user.teacher_profile:
            roles.append('teacher')
        if hasattr(user, 'parent_profile') and user.parent_profile:
            roles.append('parent')
        if hasattr(user, 'admin_profile') and user.admin_profile:
            roles.append('admin')
        if hasattr(user, 'school_admin_profiles') and user.school_admin_profiles.exists():
            roles.append('school_admin')
        print("roles: ", roles)
            
        return roles

