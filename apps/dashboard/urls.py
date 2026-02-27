"""
URL patterns for Dashboard app.
"""
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.admin_dashboard, name='home'),
    path('users/', views.user_list, name='user_list'),
    path('logs/', views.generation_logs, name='generation_logs'),
]
