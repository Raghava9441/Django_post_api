from rest_framework.routers import DefaultRouter
from django.urls import path, include
router = DefaultRouter()
from rest_framework.authtoken.views import obtain_auth_token
from . import views

router.register(r'users', views.UserViewSet, basename='user')
router.register(r'categories', views.CategoryViewSet, basename='category')
router.register(r'tags', views.TagViewSet, basename='tag')
router.register(r'posts', views.PostViewSet, basename='post')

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

public_urlpatterns = [
    path('public/posts/', views.public_posts, name='public_posts'),
    path('public/featured/', views.featured_posts, name='featured_posts'),
    path('public/search/', views.search_posts, name='search_posts'),
]


urlpatterns = [
   # Auth endpoints
    path('auth/', include(auth_urlpatterns)),
    
    # Main API endpoints (via router)
    path('', include(router.urls)),
    
    # Public endpoints
    path('public/', include(public_urlpatterns)),
    
    # Statistics
    # path('stats/', include(stats_urlpatterns)),
    
    # Health check
    path('', include(health_urlpatterns)),
    
    # Django REST framework browsable API auth
    path('api-auth/', include('rest_framework.urls')),
]

