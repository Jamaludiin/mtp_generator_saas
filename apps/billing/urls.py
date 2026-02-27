"""
URL patterns for Billing app.
"""
from django.urls import path
from . import views

app_name = 'billing'

urlpatterns = [
    path('pricing/', views.pricing, name='pricing'),
    path('subscription/', views.subscription, name='subscription'),
]
