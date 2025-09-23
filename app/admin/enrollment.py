from django.contrib import admin
from app.models import Enrollment, SchoolYearParent, StudentParent


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['classroom_enroll_id', 'student', 'classroom', 'status', 'enrollment_date', 'is_active', 'created_at']
    list_filter = ['status', 'is_active', 'created_at', 'classroom__school_year_level__school_year_category__school_year__school']
    search_fields = ['classroom_enroll_id', 'student__user__first_name', 'student__user__last_name']
    ordering = ['classroom', 'classroom_enroll_id']
    readonly_fields = ['classroom_enroll_qr', 'created_at', 'updated_at']
    date_hierarchy = 'enrollment_date'


@admin.register(SchoolYearParent)
class SchoolYearParentAdmin(admin.ModelAdmin):
    list_display = ['parent', 'school_year', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'school_year__school']
    search_fields = ['parent__user__first_name', 'parent__user__last_name', 'school_year__school__school_name']
    ordering = ['school_year', 'parent__user__last_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(StudentParent)
class StudentParentAdmin(admin.ModelAdmin):
    list_display = ['enrollment', 'school_year_parent', 'relationship', 'is_active', 'created_at']
    list_filter = ['relationship', 'is_active', 'created_at']
    search_fields = [
        'enrollment__student__user__first_name',
        'enrollment__student__user__last_name',
        'school_year_parent__parent__user__first_name',
        'school_year_parent__parent__user__last_name'
    ]
    ordering = ['enrollment']
    readonly_fields = ['created_at', 'updated_at']
