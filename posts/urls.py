from rest_framework.routers import DefaultRouter
from django.urls import path, include
router = DefaultRouter()
from rest_framework.authtoken.views import obtain_auth_token
from . import views

health_urlpatterns = [
    path('health/', views.health_check, name='health_check'),
]

auth_urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('token/', obtain_auth_token, name='api_token_auth'),
]


urlpatterns = [
    path('', include(health_urlpatterns)),
    path('auth/', include(auth_urlpatterns)),
]

