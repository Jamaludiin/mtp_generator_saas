"""
Admin configuration for Users app.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom admin for User model."""
    
    list_display = ('email', 'full_name', 'subscription_tier', 'mtp_generated_this_month', 
                    'sow_generated_this_month', 'is_active', 'created_at')
    list_filter = ('subscription_tier', 'is_active', 'is_staff', 'created_at')
    search_fields = ('email', 'full_name', 'organization')
    ordering = ('-created_at',)
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('full_name', 'organization')}),
        ('Subscription', {'fields': ('subscription_tier', 'stripe_customer_id', 'stripe_subscription_id')}),
        ('Usage', {'fields': ('mtp_generated_this_month', 'sow_generated_this_month', 
                              'tokens_used_this_month', 'usage_reset_date')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'created_at')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'full_name', 'organization'),
        }),
    )
    
    readonly_fields = ('created_at', 'last_login')
