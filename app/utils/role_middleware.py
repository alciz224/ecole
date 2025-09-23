# src/utils/role_middleware.py
from django.utils.deprecation import MiddlewareMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib.auth import REDIRECT_FIELD_NAME
from utils.role_session import RoleSessionManager



class RoleMiddleware(MiddlewareMixin):
    def process_request(self, request):
        # Only process authenticated users
        if hasattr(request, 'user') and request.user.is_authenticated:
            # Skip for role selection and logout views
            excluded_paths = [
                reverse('role_selection') if hasattr(request, 'resolver_match') else None,
                reverse('logout') if hasattr(request, 'resolver_match') else None,
            ]
            excluded_paths = [path for path in excluded_paths if path is not None]
            
            if (request.path not in excluded_paths and 
                not request.path.startswith('/admin/') and
                not request.path.startswith('/static/') and
                not request.path.startswith('/media/')):
                
                # If user has roles but no current role set, redirect to role selection
                available_roles = RoleSessionManager.get_user_roles(request.user)
                if available_roles and not RoleSessionManager.get_role(request):
                    # Only redirect if we're not already going to role selection
                    if request.path != reverse('role_selection', default='/role/select/'):
                        return redirect('role_selection')
