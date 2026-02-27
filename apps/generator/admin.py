"""
Admin configuration for Generator app.
"""
from django.contrib import admin
from .models import GenerationRequest, UploadedDocument


@admin.register(GenerationRequest)
class GenerationRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'type', 'course_code', 'status', 'tokens_used', 'created_at')
    list_filter = ('type', 'status', 'llm_provider', 'created_at')
    search_fields = ('user__email', 'course_code', 'course_name')
    readonly_fields = ('created_at', 'completed_at')
    ordering = ('-created_at',)


@admin.register(UploadedDocument)
class UploadedDocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'doc_type', 'original_filename', 'week_number', 'created_at')
    list_filter = ('doc_type', 'created_at')
    search_fields = ('user__email', 'original_filename')
    ordering = ('-created_at',)
