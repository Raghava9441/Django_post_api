from django.shortcuts import render
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework import status, permissions
from rest_framework.response import Response
from django.utils import timezone
# Create your views here.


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