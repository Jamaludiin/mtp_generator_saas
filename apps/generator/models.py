"""
Models for Generator app - tracks generation requests and files.
"""
from django.db import models
from django.conf import settings


class GenerationRequest(models.Model):
    """Tracks each MTP/SOW generation request."""
    
    TYPE_CHOICES = [
        ('mtp', 'Micro Teaching Plan'),
        ('sow', 'Scheme of Work'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='generation_requests'
    )
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Input files info (JSON)
    input_files = models.JSONField(default=dict)
    
    # Course info
    course_code = models.CharField(max_length=20, blank=True)
    course_name = models.CharField(max_length=255, blank=True)
    
    # LLM info
    llm_provider = models.CharField(max_length=50, default='groq')
    llm_model = models.CharField(max_length=100, default='llama-3.3-70b-versatile')
    tokens_used = models.IntegerField(default=0)
    
    # Output files
    markdown_file = models.FileField(upload_to='outputs/markdown/', blank=True, null=True)
    docx_file = models.FileField(upload_to='outputs/docx/', blank=True, null=True)
    
    # Processing info
    error_message = models.TextField(blank=True)
    processing_time_ms = models.IntegerField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_type_display()} - {self.course_code or 'Unknown'} ({self.status})"


class UploadedDocument(models.Model):
    """Stores uploaded CIS, SOW, and chapter documents."""
    
    DOC_TYPE_CHOICES = [
        ('cis', 'Course Information Sheet'),
        ('sow', 'Scheme of Work'),
        ('chapter', 'Chapter Content'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_documents'
    )
    generation_request = models.ForeignKey(
        GenerationRequest,
        on_delete=models.CASCADE,
        related_name='uploaded_documents',
        null=True,
        blank=True
    )
    
    doc_type = models.CharField(max_length=20, choices=DOC_TYPE_CHOICES)
    file = models.FileField(upload_to='uploads/')
    original_filename = models.CharField(max_length=255)
    content_text = models.TextField(blank=True)  # Extracted text content
    
    # For chapter docs
    week_number = models.IntegerField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_doc_type_display()} - {self.original_filename}"
