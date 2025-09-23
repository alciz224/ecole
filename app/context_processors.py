def current_role_context(request):
  
    """Add current role to template context"""
    from app.utils.role_session import RoleSessionManager
    return {
        
        'current_role': RoleSessionManager.get_role(request),
        'available_roles': RoleSessionManager.get_user_roles(request.user) if request.user.is_authenticated else []    
    }
