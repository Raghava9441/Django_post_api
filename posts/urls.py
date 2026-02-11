from rest_framework.routers import DefaultRouter
from django.urls import path, include
router = DefaultRouter()
from . import views

health_urlpatterns = [
    path('health/', views.health_check, name='health_check'),
]

urlpatterns = [
    path('', include(health_urlpatterns)),
]

