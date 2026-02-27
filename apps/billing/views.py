"""
Views for Billing app - Phase 2.
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def pricing(request):
    """Pricing page."""
    return render(request, 'billing/pricing.html')


@login_required
def subscription(request):
    """Manage subscription page - placeholder for Phase 2."""
    return render(request, 'billing/subscription.html')
