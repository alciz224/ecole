# interface/base_ui/urls.py
from django.urls import path
from app.views import CreateProfileView, DashboardRedirectView, RoleSelectionView, SwitchRoleView, UserProfileManagementView, AssignSchoolAdminView, ManageSchoolAdminAssignmentView

urlpatterns = [

    path('dashboard/', DashboardRedirectView.as_view(), name='dashboard_redirect'),
    path('role/select/', RoleSelectionView.as_view(), name='role_selection'),
    path('role/switch/', SwitchRoleView.as_view(), name='switch_role'),
    path('users/<int:user_id>/profiles/', UserProfileManagementView.as_view(), name='profile_management'),
    path('users/<int:user_id>/profiles/create/<str:profile_type>/', CreateProfileView.as_view(), name='create_profile'),
    path('users/<int:user_id>/profiles/assign-school-admin/', AssignSchoolAdminView.as_view(), name='assign_school_admin'),
    path('profiles/school-admin/<int:assignment_id>/', ManageSchoolAdminAssignmentView.as_view(), name='manage_school_admin'),
]
