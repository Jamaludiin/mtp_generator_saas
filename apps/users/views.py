"""
Views for Users app.
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods


def home(request):
    """Landing page."""
    if request.user.is_authenticated:
        return redirect('generator:home')
    return render(request, 'home.html')


@login_required
def profile(request):
    """User profile page."""
    user = request.user
    limits = user.get_tier_limits()
    
    context = {
        'user': user,
        'limits': limits,
        'mtp_remaining': limits['mtp_limit'] - user.mtp_generated_this_month if limits['mtp_limit'] != -1 else 'Unlimited',
        'sow_remaining': limits['sow_limit'] - user.sow_generated_this_month if limits['sow_limit'] != -1 else 'Unlimited',
    }
    return render(request, 'users/profile.html', context)


@login_required
@require_http_methods(["POST"])
def update_profile(request):
    """Update user profile."""
    user = request.user
    user.full_name = request.POST.get('full_name', user.full_name)
    user.organization = request.POST.get('organization', user.organization)
    user.save(update_fields=['full_name', 'organization'])
    
    messages.success(request, 'Profile updated successfully!')
    
    # Return partial for HTMX
    if request.htmx:
        return render(request, 'users/partials/profile_form.html', {'user': user})
    
    return redirect('users:profile')
