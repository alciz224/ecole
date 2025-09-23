# mixins/role_mixins.py
from django.contrib.auth.mixins import LoginRequiredMixin, AccessMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.contrib import messages
from app.utils.role_session import RoleSessionManager

class RoleRequiredMixin(AccessMixin):
    """Verify that the current user has the required role."""
    required_role = None
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
            
        current_role = RoleSessionManager.get_role(request)
        
        if not current_role:
            return redirect('app:role_selection')
            
        if self.required_role and current_role != self.required_role:
            return self.handle_no_permission()
            # raise PermissionDenied("You don't have permission to access this page.")
            
        return super().dispatch(request, *args, **kwargs)
    
    def handle_no_permission(self):
        from django.shortcuts import render
        
        messages.error(self.request, "You don't have permission to access this page.")
        return render(self.request, 'app/page/unauthorized.html') 


class StudentRequiredMixin(RoleRequiredMixin):
    required_role = 'student'

class TeacherRequiredMixin(RoleRequiredMixin):
    required_role = 'teacher'

class AdminRequiredMixin(RoleRequiredMixin):
    required_role = 'admin'

class ParentRequiredMixin(RoleRequiredMixin):
    required_role = 'parent'

class SchoolAdminRequiredMixin(RoleRequiredMixin):
    required_role = 'school_admin'

class MultiRoleRequiredMixin(AccessMixin):
    """Allow multiple roles to access the view."""
    allowed_roles = []
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
            
        current_role = RoleSessionManager.get_role(request)
        
        if not current_role:
            return redirect('role_selection')
            
        if current_role not in self.allowed_roles:
            raise PermissionDenied("You don't have permission to access this page.")
            
        return super().dispatch(request, *args, **kwargs)
