"""
Views for Dashboard app - Admin analytics.
"""
from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from datetime import timedelta

from apps.users.models import User
from apps.generator.models import GenerationRequest


@staff_member_required
def admin_dashboard(request):
    """Admin dashboard with analytics."""
    
    # Date range
    today = timezone.now().date()
    last_30_days = today - timedelta(days=30)
    
    # User stats
    total_users = User.objects.count()
    new_users_30d = User.objects.filter(created_at__date__gte=last_30_days).count()
    
    # Subscription breakdown
    subscription_stats = User.objects.values('subscription_tier').annotate(
        count=Count('id')
    )
    
    # Generation stats
    total_generations = GenerationRequest.objects.count()
    generations_30d = GenerationRequest.objects.filter(
        created_at__date__gte=last_30_days
    ).count()
    
    # Generation by type
    generation_by_type = GenerationRequest.objects.values('type').annotate(
        count=Count('id')
    )
    
    # Recent generations
    recent_generations = GenerationRequest.objects.select_related('user').order_by('-created_at')[:20]
    
    # Daily generation counts for chart
    daily_generations = GenerationRequest.objects.filter(
        created_at__date__gte=last_30_days
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date')
    
    # Token usage
    total_tokens = GenerationRequest.objects.aggregate(
        total=Sum('tokens_used')
    )['total'] or 0
    
    context = {
        'total_users': total_users,
        'new_users_30d': new_users_30d,
        'subscription_stats': subscription_stats,
        'total_generations': total_generations,
        'generations_30d': generations_30d,
        'generation_by_type': generation_by_type,
        'recent_generations': recent_generations,
        'daily_generations': list(daily_generations),
        'total_tokens': total_tokens,
    }
    
    return render(request, 'dashboard/admin_dashboard.html', context)


@staff_member_required
def user_list(request):
    """List all users."""
    users = User.objects.all().order_by('-created_at')
    return render(request, 'dashboard/user_list.html', {'users': users})


@staff_member_required
def generation_logs(request):
    """View all generation logs."""
    logs = GenerationRequest.objects.select_related('user').order_by('-created_at')
    return render(request, 'dashboard/generation_logs.html', {'logs': logs})
