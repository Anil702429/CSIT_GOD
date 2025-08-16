from django.shortcuts import redirect
from django.urls import reverse
from django.contrib.auth import get_user

class AuthenticationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # List of URLs that don't require authentication
        public_urls = [
            '/login/',
            '/signup/',
            '/logout/',
            '/about/',
            '/semesters/',
            '/community/',
            '/contact/',
            '/ai-assistant/',
        ]
        
        # Check if the current path is in public URLs
        current_path = request.path_info
        
        # Allow access to static and media files
        if current_path.startswith('/static/') or current_path.startswith('/media/'):
            response = self.get_response(request)
            return response
        
        # Allow all admin URLs to bypass authentication
        if current_path.startswith('/admin/'):
            response = self.get_response(request)
            return response
        
        # Check if user is authenticated
        user = get_user(request)
        
        # If user is not authenticated and trying to access a protected page
        if not user.is_authenticated and current_path not in public_urls:
            return redirect('login')
        
        response = self.get_response(request)
        return response 