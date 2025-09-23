from django.contrib import admin
from app.models import (
    School, SchoolYear, SchoolYearCategory, SchoolYearLevel,
    SchoolYearTrack, Classroom, SchoolYearTeacher, Course
)


class SchoolYearInline(admin.TabularInline):
    model = SchoolYear
    extra = 1
    fields = ['academic_year', 'is_current', 'is_active']


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ['school_name', 'school_type', 'region', 'prefecture', 'is_active', 'created_at']
    list_filter = ['school_type', 'region', 'prefecture', 'is_active', 'created_at']
    search_fields = ['school_name', 'region__nom', 'prefecture__nom']
    ordering = ['school_name']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [SchoolYearInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('school_type', 'school_name', 'address')
        }),
        ('Location', {
            'fields': ('region', 'prefecture', 'sous_prefecture', 'quartier')
        }),
        ('Contact Information', {
            'fields': ('phone_number', 'email', 'website', 'logo')
        }),
        ('Status', {
            'fields': ('is_active', 'created_at', 'updated_at')
        }),
    )


class SchoolYearCategoryInline(admin.TabularInline):
    model = SchoolYearCategory
    extra = 1
    fields = ['category', 'head_of_category', 'is_active']


@admin.register(SchoolYear)
class SchoolYearAdmin(admin.ModelAdmin):
    list_display = ['school', 'academic_year', 'is_current', 'is_active', 'created_at']
    list_filter = ['is_current', 'is_active', 'created_at', 'school__region']
    search_fields = ['school__school_name', 'academic_year__name']
    ordering = ['-academic_year__start_year', 'school__school_name']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [SchoolYearCategoryInline]


class SchoolYearLevelInline(admin.TabularInline):
    model = SchoolYearLevel
    extra = 1
    fields = ['category_level', 'is_exam_level', 'max_score', 'is_active']


class SchoolYearTrackInline(admin.TabularInline):
    model = SchoolYearTrack
    extra = 1
    fields = ['category_track', 'is_active']


@admin.register(SchoolYearCategory)
class SchoolYearCategoryAdmin(admin.ModelAdmin):
    list_display = ['category', 'school_year', 'head_of_category', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'school_year__school']
    search_fields = ['category__name', 'school_year__school__school_name']
    ordering = ['school_year', 'category__order_number']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [SchoolYearLevelInline, SchoolYearTrackInline]


class ClassroomInline(admin.TabularInline):
    model = Classroom
    extra = 1
    fields = ['name', 'capacity', 'is_active']
    readonly_fields = ['name']


@admin.register(SchoolYearLevel)
class SchoolYearLevelAdmin(admin.ModelAdmin):
    list_display = ['category_level', 'school_year_category', 'is_exam_level', 'max_score', 'is_active', 'created_at']
    list_filter = ['is_exam_level', 'is_active', 'created_at', 'school_year_category__school_year__school']
    search_fields = ['category_level__name', 'school_year_category__category__name']
    ordering = ['school_year_category', 'category_level__order_number']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ClassroomInline]


@admin.register(SchoolYearTrack)
class SchoolYearTrackAdmin(admin.ModelAdmin):
    list_display = ['category_track', 'school_year_category', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'school_year_category__school_year__school']
    search_fields = ['category_track__name', 'category_track__code']
    ordering = ['school_year_category', 'category_track__name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ['name', 'school_year_level', 'school_year_track', 'capacity', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'school_year_level__school_year_category__school_year__school']
    search_fields = ['name', 'school_year_level__category_level__name']
    ordering = ['school_year_level__school_year_category__school_year__school', 'name']
    readonly_fields = ['name', 'created_at', 'updated_at']


@admin.register(SchoolYearTeacher)
class SchoolYearTeacherAdmin(admin.ModelAdmin):
    list_display = ['teacher', 'school_year', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'school_year__school']
    search_fields = ['teacher__user__first_name', 'teacher__user__last_name', 'school_year__school__school_name']
    ordering = ['school_year', 'teacher__user__last_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['subject', 'classroom', 'school_year_teacher', 'coefficient', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'classroom__school_year_level__school_year_category__school_year__school']
    search_fields = ['subject__name', 'classroom__name', 'school_year_teacher__teacher__user__first_name']
    ordering = ['classroom', 'subject__name']
    readonly_fields = ['created_at', 'updated_at']
