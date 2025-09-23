from django.contrib import admin
from app.models import (
    AcademicYear, Term, Category, CategoryLevel, 
    CategoryTrack, Subject, MarkType
)


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ['name', 'start_year', 'end_year', 'is_current', 'is_active', 'created_at']
    list_filter = ['is_current', 'is_active', 'created_at']
    search_fields = ['name']
    ordering = ['-start_year']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Term)
class TermAdmin(admin.ModelAdmin):
    list_display = ['name', 'order_number', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name']
    ordering = ['order_number']
    readonly_fields = ['created_at', 'updated_at']


class CategoryLevelInline(admin.TabularInline):
    model = CategoryLevel
    extra = 1
    fields = ['name', 'order_number', 'is_active']
    ordering = ['order_number']


class CategoryTrackInline(admin.TabularInline):
    model = CategoryTrack
    extra = 1
    fields = ['name', 'code', 'is_active']
    ordering = ['name']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'has_tracks', 'order_number', 'is_active', 'created_at']
    list_filter = ['has_tracks', 'is_active', 'created_at']
    search_fields = ['name']
    ordering = ['order_number']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [CategoryLevelInline, CategoryTrackInline]


@admin.register(CategoryLevel)
class CategoryLevelAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'order_number', 'is_active', 'created_at']
    list_filter = ['category', 'is_active', 'created_at']
    search_fields = ['name', 'category__name']
    ordering = ['category', 'order_number']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(CategoryTrack)
class CategoryTrackAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'category', 'is_active', 'created_at']
    list_filter = ['category', 'is_active', 'created_at']
    search_fields = ['name', 'code', 'category__name']
    ordering = ['category', 'name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'code']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(MarkType)
class MarkTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_academic', 'is_active', 'created_at']
    list_filter = ['is_academic', 'is_active', 'created_at']
    search_fields = ['name', 'code']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']
