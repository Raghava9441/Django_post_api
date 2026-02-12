from django.shortcuts import render
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework import status, permissions
from rest_framework.response import Response
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from django.contrib.auth import authenticate, login, logout
from rest_framework import viewsets, permissions, status, filters
from django.db.models import Count, Q
from .models import Category, Post,Tag
from django.contrib.auth import get_user_model
from .serializers import (
    UserSerializer, RegisterSerializer, LoginSerializer,
    CategorySerializer, CategoryCreateSerializer,
    TagSerializer, TagCreateSerializer,
    PostListSerializer, PostDetailSerializer, PostCreateSerializer, PostUpdateSerializer,
    PostPublishSerializer, BulkPostSerializer,
    UserWithPostsSerializer, CategoryWithPostsSerializer, TagWithPostsSerializer,
    UserStatsSerializer, SiteStatsSerializer
)
# Create your views here.
User = get_user_model()

# ============================================
# AUTHENTICATION VIEWS
# ============================================

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'user': UserSerializer(user).data,
                'token': token.key,
                'message': 'Registration successful'
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']
            
            # Authenticate using email
            user = authenticate(request, username=email, password=password)
            
            if user:
                login(request, user)
                token, created = Token.objects.get_or_create(user=user)
                return Response({
                    'user': UserSerializer(user).data,
                    'token': token.key,
                    'message': 'Login successful'
                })
            return Response(
                {'error': 'Invalid email or password'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(APIView):
    def post(self, request):
        # Delete token if using token auth
        Token.objects.filter(user=request.user).delete()
        logout(request)
        return Response({'message': 'Logged out successfully'})
    
class ProfileView(APIView):
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    
    def put(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    
    
# ============================================
# CATEGORY VIEWSET
# ============================================
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at', 'updated_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return CategoryCreateSerializer
        return CategorySerializer
    
    def get_queryset(self):
        queryset = Category.objects.annotate(
            post_count=Count('posts')
        )
        
        # Filter by minimum posts
        min_posts = self.request.query_params.get('min_posts')
        if min_posts:
            queryset = queryset.filter(post_count__gte=int(min_posts))
        
        return queryset


# ============================================
# TAG VIEWSET
# ============================================

class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['name', 'created_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return TagCreateSerializer
        return TagSerializer
    
    def get_queryset(self):
        queryset = Tag.objects.annotate(
            post_count=Count('posts')
        )
        
        # Filter by minimum posts
        min_posts = self.request.query_params.get('min_posts')
        if min_posts:
            queryset = queryset.filter(post_count__gte=int(min_posts))
        
        return queryset
    
    @action(detail=True, methods=['get'])
    def posts(self, request, pk=None):
        """Get all posts with this tag"""
        tag = self.get_object()
        posts = tag.posts.all()
        serializer = PostListSerializer(posts, many=True)
        return Response(serializer.data)


# ============================================
# POST VIEWSET
# ============================================

class PostViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'content', 'excerpt']
    ordering_fields = ['created_at', 'updated_at', 'published_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return PostListSerializer
        elif self.action == 'create':
            return PostCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return PostUpdateSerializer
        return PostDetailSerializer
    
    def get_queryset(self):
        queryset = Post.objects.select_related('author', 'category').prefetch_related('tags')
        
        # Apply filters based on query parameters
        status_param = self.request.query_params.get('status')
        category_id = self.request.query_params.get('category')
        tag_id = self.request.query_params.get('tag')
        author_id = self.request.query_params.get('author')
        search = self.request.query_params.get('search')
        
        # Status filter
        if status_param:
            queryset = queryset.filter(status=status_param)
        
        # Category filter
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        # Tag filter
        if tag_id:
            queryset = queryset.filter(tags__id=tag_id)
        
        # Author filter
        if author_id:
            queryset = queryset.filter(author_id=author_id)
        
        # Search filter
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(content__icontains=search) |
                Q(excerpt__icontains=search)
            )
        
        # For non-authenticated users, only show published posts
        if not self.request.user.is_authenticated:
            queryset = queryset.filter(status='published')
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(author=self.request.user)
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """Publish/unpublish a post"""
        post = self.get_object()
        serializer = PostPublishSerializer(post, data=request.data, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def bulk_action(self, request):
        """Bulk publish/unpublish/delete posts"""
        serializer = BulkPostSerializer(data=request.data)
        
        if serializer.is_valid():
            ids = serializer.validated_data['ids']
            action_type = serializer.validated_data['action']
            
            posts = Post.objects.filter(id__in=ids)
            
            if action_type == 'publish':
                posts.update(status='published', published_at=timezone.now())
                message = f'{len(posts)} posts published'
            
            elif action_type == 'unpublish':
                posts.update(status='draft')
                message = f'{len(posts)} posts unpublished'
            
            elif action_type == 'delete':
                count = posts.count()
                posts.delete()
                message = f'{count} posts deleted'
            
            return Response({'message': message})
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'])
    def related(self, request, pk=None):
        """Get related posts (same category or tags)"""
        post = self.get_object()
        
        # Get posts with same category (excluding current)
        same_category = Post.objects.filter(
            category=post.category,
            status='published'
        ).exclude(id=post.id)[:5]
        
        # Get posts with same tags (excluding current)
        same_tags = Post.objects.filter(
            tags__in=post.tags.all(),
            status='published'
        ).exclude(id=post.id).distinct()[:5]
        
        # Combine and remove duplicates
        related_posts = list(same_category) + list(same_tags)
        seen_ids = set()
        unique_posts = []
        
        for p in related_posts:
            if p.id not in seen_ids:
                seen_ids.add(p.id)
                unique_posts.append(p)
        
        serializer = PostListSerializer(unique_posts[:10], many=True)
        return Response(serializer.data)
    

# ============================================
# USER VIEWSET
# ============================================

class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['username', 'date_joined', 'last_login']
    
    def get_serializer_class(self):
        if self.action == 'retrieve' and self.request.query_params.get('with_posts'):
            return UserWithPostsSerializer
        return UserSerializer
    
    @action(detail=True, methods=['get'])
    def posts(self, request, pk=None):
        """Get all posts by a user"""
        user = self.get_object()
        posts = user.posts.all()
        
        # Apply filters
        status = request.query_params.get('status')
        if status:
            posts = posts.filter(status=status)
        
        serializer = PostListSerializer(posts, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """Get user statistics"""
        user = self.get_object()
        
        stats = {
            'user_id': user.id,
            'username': user.username,
            'email': user.email,
            'total_posts': user.posts.count(),
            'published_posts': user.posts.filter(status='published').count(),
            'draft_posts': user.posts.filter(status='draft').count(),
            'last_post_date': user.posts.order_by('-created_at').first().created_at if user.posts.exists() else None
        }
        
        serializer = UserStatsSerializer(stats)
        return Response(serializer.data)


# ============================================
# STATISTICS VIEWS
# ============================================

class SiteStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        stats = {
            'total_users': User.objects.count(),
            'total_posts': Post.objects.count(),
            'total_categories': Category.objects.count(),
            'total_tags': Tag.objects.count(),
            'published_posts': Post.objects.filter(status='published').count(),
            'draft_posts': Post.objects.filter(status='draft').count(),
            'latest_posts': Post.objects.filter(status='published').order_by('-created_at')[:10]
        }
        
        serializer = SiteStatsSerializer(stats)
        return Response(serializer.data)


# ============================================
# PUBLIC API VIEWS
# ============================================

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def public_posts(request):
    """Public endpoint for published posts"""
    posts = Post.objects.filter(status='published').order_by('-published_at')
    
    # Pagination
    page = int(request.query_params.get('page', 1))
    per_page = int(request.query_params.get('per_page', 10))
    start = (page - 1) * per_page
    end = start + per_page
    
    total = posts.count()
    posts_page = posts[start:end]
    
    serializer = PostListSerializer(posts_page, many=True)
    
    return Response({
        'page': page,
        'per_page': per_page,
        'total': total,
        'total_pages': (total + per_page - 1) // per_page,
        'posts': serializer.data
    })


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def featured_posts(request):
    """Get featured posts (most recent published)"""
    posts = Post.objects.filter(status='published').order_by('-published_at')[:5]
    serializer = PostListSerializer(posts, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def search_posts(request):
    """Search posts"""
    query = request.query_params.get('q', '')
    
    if not query:
        return Response({'error': 'Search query required'}, status=400)
    
    posts = Post.objects.filter(
        Q(title__icontains=query) |
        Q(content__icontains=query) |
        Q(excerpt__icontains=query),
        status='published'
    ).order_by('-published_at')
    
    serializer = PostListSerializer(posts, many=True)
    return Response({
        'query': query,
        'count': posts.count(),
        'results': serializer.data
    })



@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def health_check(request):
    """Health check endpoint"""
    return Response({
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'service': 'Post Management API',
        'version': '1.0.0'
    })