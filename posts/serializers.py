# FIXED serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import CustomUser, Category, Tag, Post
from django.contrib.auth.password_validation import validate_password

User = get_user_model()

# ============================================
# 1. USER SERIALIZERS
# ============================================

class UserSerializer(serializers.ModelSerializer):
    post_count = serializers.IntegerField(
        source='posts.count', 
        read_only=True
    )
    
    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'bio', 'profile_picture', 'website', 'location',
            'date_joined', 'last_login', 'is_active', 'post_count'
        ]
        read_only_fields = ['date_joined', 'last_login', 'is_active']


class RegisterSerializer(serializers.ModelSerializer):  # Fixed typo: RegisterSeralizer -> RegisterSerializer
    password = serializers.CharField(
        write_only=True, 
        required=True, 
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    
    password2 = serializers.CharField(
        write_only=True, 
        required=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = CustomUser
        fields = [
            'username', 'email', 'password', 'password2',
            'first_name', 'last_name', 'bio', 'website', 'location'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )
        
        if CustomUser.objects.filter(email=attrs['email']).exists():
            raise serializers.ValidationError(
                {"email": "A user with this email already exists."}
            )
        
        if CustomUser.objects.filter(username=attrs['username']).exists():
            raise serializers.ValidationError(
                {"username": "A user with this username already exists."}
            )
        
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password2')
        user = CustomUser.objects.create_user(**validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    """Add this missing serializer"""
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        required=True, 
        write_only=True,
        style={'input_type': 'password'}
    )


# ============================================
# 2. CATEGORY SERIALIZERS
# ============================================

class CategorySerializer(serializers.ModelSerializer):  # Fixed: ModelField -> ModelSerializer
    post_count = serializers.IntegerField(
        source='posts.count', 
        read_only=True
    )
    
    class Meta:
        model = Category  # Fixed: model:Category -> model = Category
        fields = [
            'id', 'name', 'slug', 'description',
            'post_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['slug', 'created_at', 'updated_at']  # Fixed indentation


class CategoryCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['name', 'description']
    
    def create(self, validated_data):
        return Category.objects.create(**validated_data)


# ============================================
# 3. TAG SERIALIZERS
# ============================================

class TagSerializer(serializers.ModelSerializer):
    post_count = serializers.IntegerField(
        source='posts.count', 
        read_only=True
    )
    
    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug', 'post_count', 'created_at']
        read_only_fields = ['slug', 'created_at']


class TagCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['name']


# ============================================
# 4. POST SERIALIZERS
# ============================================

class PostListSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    excerpt = serializers.CharField(read_only=True)
    
    class Meta:
        model = Post
        fields = [
            'id', 'title', 'slug', 'excerpt',
            'author', 'category', 'tags', 'status',
            'created_at', 'updated_at', 'published_at'
        ]
        read_only_fields = [
            'slug', 'excerpt', 'created_at', 
            'updated_at', 'published_at'
        ]


class PostDetailSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source='category',
        write_only=True,
        required=False,
        allow_null=True
    )
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        source='tags',
        many=True,
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Post
        fields = [
            'id', 'title', 'slug', 'content', 'excerpt',
            'author', 'category', 'category_id',
            'tags', 'tag_ids', 'status',
            'created_at', 'updated_at', 'published_at',
            'is_published'
        ]
        read_only_fields = [
            'slug', 'excerpt', 'author', 'created_at',
            'updated_at', 'published_at', 'is_published'
        ]
    
    def create(self, validated_data):
        tags_data = validated_data.pop('tags', [])
        validated_data['author'] = self.context['request'].user
        post = Post.objects.create(**validated_data)
        
        if tags_data:
            post.tags.set(tags_data)
        
        return post
    
    def update(self, instance, validated_data):
        tags_data = validated_data.pop('tags', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        instance.save()
        
        if tags_data is not None:
            instance.tags.set(tags_data)
        
        return instance


class PostCreateSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source='category',
        write_only=True,
        required=False,
        allow_null=True
    )
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        source='tags',
        many=True,
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Post
        fields = [
            'title', 'content', 'category_id',
            'tag_ids', 'status'
        ]
    
    def create(self, validated_data):
        validated_data['author'] = self.context['request'].user
        return super().create(validated_data)


class PostUpdateSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source='category',
        write_only=True,
        required=False,
        allow_null=True
    )
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        source='tags',
        many=True,
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Post
        fields = [
            'title', 'content', 'category_id',
            'tag_ids', 'status'
        ]


# ============================================
# 5. NESTED SERIALIZERS
# ============================================

class UserWithPostsSerializer(UserSerializer):
    posts = PostListSerializer(many=True, read_only=True)
    
    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ['posts']


class CategoryWithPostsSerializer(CategorySerializer):
    posts = PostListSerializer(many=True, read_only=True)
    
    class Meta(CategorySerializer.Meta):
        fields = CategorySerializer.Meta.fields + ['posts']


class TagWithPostsSerializer(TagSerializer):
    posts = PostListSerializer(many=True, read_only=True)
    
    class Meta(TagSerializer.Meta):
        fields = TagSerializer.Meta.fields + ['posts']


# ============================================
# 6. SPECIALIZED SERIALIZERS
# ============================================

class PostPublishSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=['draft', 'published'],
        required=True
    )
    
    def update(self, instance, validated_data):
        instance.status = validated_data.get('status', instance.status)
        
        if instance.status == 'published' and not instance.published_at:
            from django.utils import timezone
            instance.published_at = timezone.now()
        
        instance.save()
        return instance


class BulkPostSerializer(serializers.Serializer):
    ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True
    )
    action = serializers.ChoiceField(
        choices=['publish', 'unpublish', 'delete'],
        required=True
    )


# ============================================
# 7. STATISTICS SERIALIZERS
# ============================================

class UserStatsSerializer(serializers.Serializer):
    user_id = serializers.IntegerField(source='id', read_only=True)
    username = serializers.CharField(read_only=True)
    email = serializers.CharField(read_only=True)
    total_posts = serializers.IntegerField(read_only=True)
    published_posts = serializers.IntegerField(read_only=True)
    draft_posts = serializers.IntegerField(read_only=True)
    last_post_date = serializers.DateTimeField(read_only=True)


class SiteStatsSerializer(serializers.Serializer):
    total_users = serializers.IntegerField()
    total_posts = serializers.IntegerField()
    total_categories = serializers.IntegerField()
    total_tags = serializers.IntegerField()
    published_posts = serializers.IntegerField()
    draft_posts = serializers.IntegerField()
    latest_posts = PostListSerializer(many=True)