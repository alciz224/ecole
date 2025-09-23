from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from app.models import Region, Prefecture, SousPrefecture, Quartier


class PrefectureInline(admin.TabularInline):
    model = Prefecture
    extra = 1
    fields = ['nom']


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ['nom']
    search_fields = ['nom']
    ordering = ['nom']
    inlines = [PrefectureInline]


class SousPrefectureInline(admin.TabularInline):
    model = SousPrefecture
    extra = 1
    fields = ['nom', 'type']


@admin.register(Prefecture)
class PrefectureAdmin(admin.ModelAdmin):
    list_display = ['nom', 'region']
    list_filter = ['region']
    search_fields = ['nom', 'region__nom']
    ordering = ['region', 'nom']
    inlines = [SousPrefectureInline]


class QuartierInline(admin.TabularInline):
    model = Quartier
    extra = 1
    fields = ['nom', 'type']


@admin.register(SousPrefecture)
class SousPrefectureAdmin(admin.ModelAdmin):
    list_display = ['nom', 'prefecture', 'type']
    list_filter = ['type', 'prefecture__region']
    search_fields = ['nom', 'prefecture__nom']
    ordering = ['prefecture', 'nom']
    inlines = [QuartierInline]


@admin.register(Quartier)
class QuartierAdmin(admin.ModelAdmin):
    list_display = ['nom', 'sous_prefecture', 'type']
    list_filter = ['type', 'sous_prefecture__prefecture__region']
    search_fields = ['nom', 'sous_prefecture__nom']
    ordering = ['sous_prefecture', 'nom']
