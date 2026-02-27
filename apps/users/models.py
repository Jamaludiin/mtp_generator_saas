"""
Custom User model for MTP Generator SaaS.
"""
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    """Custom user manager for email-based authentication."""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model with email as username and subscription tracking."""
    
    SUBSCRIPTION_CHOICES = [
        ('free', 'Free'),
        ('pro', 'Pro'),
        ('enterprise', 'Enterprise'),
    ]
    
    # Remove username, use email instead
    username = None
    email = models.EmailField('email address', unique=True)
    
    # Profile fields
    full_name = models.CharField(max_length=255, blank=True)
    organization = models.CharField(max_length=255, blank=True)
    
    # Subscription & billing
    subscription_tier = models.CharField(
        max_length=20,
        choices=SUBSCRIPTION_CHOICES,
        default='free'
    )
    stripe_customer_id = models.CharField(max_length=255, blank=True)
    stripe_subscription_id = models.CharField(max_length=255, blank=True)
    
    # Usage tracking
    mtp_generated_this_month = models.IntegerField(default=0)
    sow_generated_this_month = models.IntegerField(default=0)
    tokens_used_this_month = models.IntegerField(default=0)
    usage_reset_date = models.DateField(default=timezone.now)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
    objects = UserManager()
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return self.email
    
    def get_display_name(self):
        """Return full name or email prefix."""
        if self.full_name:
            return self.full_name
        return self.email.split('@')[0]
    
    def get_tier_limits(self):
        """Get the limits for current subscription tier."""
        from django.conf import settings
        return settings.SUBSCRIPTION_TIERS.get(self.subscription_tier, settings.SUBSCRIPTION_TIERS['free'])
    
    def can_generate_mtp(self):
        """Check if user can generate more MTPs."""
        limits = self.get_tier_limits()
        if limits['mtp_limit'] == -1:
            return True
        return self.mtp_generated_this_month < limits['mtp_limit']
    
    def can_generate_sow(self):
        """Check if user can generate more SOWs."""
        limits = self.get_tier_limits()
        if limits['sow_limit'] == -1:
            return True
        return self.sow_generated_this_month < limits['sow_limit']
    
    def increment_usage(self, doc_type, tokens=0):
        """Increment usage counters."""
        if doc_type == 'mtp':
            self.mtp_generated_this_month += 1
        elif doc_type == 'sow':
            self.sow_generated_this_month += 1
        self.tokens_used_this_month += tokens
        self.save(update_fields=['mtp_generated_this_month', 'sow_generated_this_month', 'tokens_used_this_month'])
    
    def reset_monthly_usage(self):
        """Reset monthly usage counters."""
        self.mtp_generated_this_month = 0
        self.sow_generated_this_month = 0
        self.tokens_used_this_month = 0
        self.usage_reset_date = timezone.now()
        self.save()
