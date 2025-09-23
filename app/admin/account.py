"""ere's a well-structured `admin.py` file for your Django models, providing a clean and user-friendly interface in the Django admin panel. It includes customizations such as list displays, filters, search fields, and inlines where applicable.


"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from app.models import CustomUser, Teacher, Student, Parent, Admin, SchoolAdmin


# CustomUser Admin
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'is_deleted', 'last_password_change')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'is_deleted')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('username',)
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {'fields': ('first_name', 'last_name', 'email', 'profile_picture')}),
        (_('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Important dates'), {'fields': ('last_login', 'date_joined', 'last_password_change')}),
        (_('Security'), {'fields': ('failed_login_attempts',)}),
        (_('Status'), {'fields': ('is_deleted',)}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'is_staff', 'is_superuser'),
        }),
    )
    readonly_fields = ('last_login', 'date_joined', 'last_password_change', 'failed_login_attempts')


# Teacher Admin
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('user', 'employee_number', 'hire_date', 'is_active', 'is_deleted')
    list_filter = ('is_active', 'is_deleted', 'hire_date')
    search_fields = ('user__username', 'user__email', 'employee_number')
    ordering = ('user__username',)
    fieldsets = (
        (None, {'fields': ('user', 'employee_number')}),
        (_('Details'), {'fields': ('hire_date', 'photo', 'teacher_profile_qr')}),
        (_('Status'), {'fields': ('is_active', 'is_deleted')}),
    )
    readonly_fields = ('teacher_profile_qr',)


# Student Admin
class StudentAdmin(admin.ModelAdmin):
    list_display = ('user', 'enrollment_number', 'date_of_birth', 'gender', 'is_active', 'is_deleted')
    list_filter = ('gender', 'is_active', 'is_deleted')
    search_fields = ('user__username', 'user__email', 'enrollment_number')
    ordering = ('user__username',)
    fieldsets = (
        (None, {'fields': ('user', 'enrollment_number')}),
        (_('Personal Info'), {'fields': ('date_of_birth', 'gender', 'photo', 'student_profile_qr')}),
        (_('Status'), {'fields': ('is_active', 'is_deleted')}),
    )
    readonly_fields = ('student_profile_qr',)


# Parent Admin
class ParentAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'is_active', 'is_deleted')
    list_filter = ('is_active', 'is_deleted')
    search_fields = ('user__username', 'user__email', 'phone_number')
    ordering = ('user__username',)
    fieldsets = (
        (None, {'fields': ('user',)}),
        (_('Contact Info'), {'fields': ('phone_number', 'address')}),
        (_('Status'), {'fields': ('is_active', 'is_deleted')}),
    )


# Admin Admin
class AdminAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_active', 'is_deleted')
    list_filter = ('is_active', 'is_deleted')
    search_fields = ('user__username', 'user__email')
    ordering = ('user__username',)
    fieldsets = (
        (None, {'fields': ('user',)}),
        (_('Status'), {'fields': ('is_active', 'is_deleted')}),
    )


# SchoolAdmin Admin
class SchoolAdminAdmin(admin.ModelAdmin):
    list_display = ('user', 'school', 'school_year', 'is_active', 'is_deleted')
    list_filter = ('school', 'school_year', 'is_active', 'is_deleted')
    search_fields = ('user__username', 'user__email', 'school__name', 'school_year__name')
    ordering = ('user__username',)
    fieldsets = (
        (None, {'fields': ('user', 'school', 'school_year')}),
        (_('Status'), {'fields': ('is_active', 'is_deleted')}),
    )


# Register models with their respective admin classes
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Teacher, TeacherAdmin)
admin.site.register(Student, StudentAdmin)
admin.site.register(Parent, ParentAdmin)
admin.site.register(Admin, AdminAdmin)
admin.site.register(SchoolAdmin, SchoolAdminAdmin)

### Key Features of This `admin.py`:

"""1. **CustomUserAdmin**:
   - Extends Django's `UserAdmin` to provide a customized admin interface for `CustomUser`.
   - Includes fields for security (e.g., `failed_login_attempts`) and status (e.g., `is_deleted`).
   - Uses `add_fieldsets` for user creation and `fieldsets` for user editing.
   - Makes certain fields like `last_login` and `failed_login_attempts` read-only.

2. **TeacherAdmin, StudentAdmin, ParentAdmin, AdminAdmin, SchoolAdminAdmin**:
   - Each model has its own admin class with tailored `list_display`, `list_filter`, `search_fields`, and `fieldsets`.
   - Fields like `teacher_profile_qr` and `student_profile_qr` are set as read-only, assuming they are auto-generated.
   - Logical grouping of fields in `fieldsets` for better usability.

3. **List Display and Filters**:
   - `list_display` shows key fields for quick identification of records.
   - `list_filter` allows filtering by common fields like `is_active`, `is_deleted`, and model-specific fields (e.g., `gender` for `Student`).
   - `search_fields` enables searching by user-related fields (e.g., `username`, `email`) and model-specific fields (e.g., `employee_number`).

4. **Ordering**:
   - Records are ordered by `username` for consistency.

5. **Translations**:
   - Uses `gettext_lazy` (`_`) for field labels, making the admin interface translatable.

6. **Model Registration**:
   - All models are registered with their respective admin classes using `admin.site.register`.

### Notes:
- Ensure that the `school.School` and `school.SchoolYear` models (referenced in `SchoolAdmin`) are defined in your `school` app and properly imported if needed.
- If you want to add more advanced features (e.g., inlines, custom actions, or custom forms), you can extend the admin classes further.
- For fields like `photo`, `profile_picture`, `teacher_profile_qr`, and `student_profile_qr`, if they are meant to store file paths or URLs, consider using `ImageField` or `URLField` instead of `CharField` for better integration with Django's file handling.

This setup provides a robust and user-friendly admin interface for managing your user-related models.

# Register your models here. """
