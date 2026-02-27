"""
URL patterns for Generator app.
"""
from django.urls import path
from . import views

app_name = 'generator'

urlpatterns = [
    path('', views.generator_home, name='home'),
    path('generate/mtp/', views.generate_mtp, name='generate_mtp'),
    path('generate/sow/', views.generate_sow, name='generate_sow'),
    path('download/<int:request_id>/<str:file_type>/', views.download_file, name='download'),
    path('history/', views.history, name='history'),
]
