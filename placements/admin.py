from django.contrib import admin
from .models import Company, Placement, Report


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'created_at')
    search_fields = ('name', 'location')


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = ('student', 'company', 'role', 'year', 'course', 'status', 'rating', 'created_at')
    list_filter = ('status', 'year', 'department', 'rating')
    search_fields = ('company__name', 'student__username', 'role', 'course')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('placement', 'reported_by', 'is_resolved', 'created_at')
    list_filter = ('is_resolved',)
