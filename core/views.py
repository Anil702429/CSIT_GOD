from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from .models import Subject, UserProfile, Badge, UserBadge
from django.contrib.auth.models import User
from .forms import UserProfileForm, StudyGoalForm
from .models import StudyGoal
from .models import Friendship

from .models import PastQuestion, Subject, Note, Book, Practical
from .models import Semester
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.utils import timezone
import json
from .ai_service import AIService
from .models import AIConversation, AIMessage
import logging
logger = logging.getLogger(__name__)

# Create your views here.

def home(request):
    # Check if user is authenticated
    if request.user.is_authenticated:
        # User is logged in, show the full homepage
        return render(request, 'home.html')
    else:
        # User is not logged in, redirect to login page
        return redirect('login')

def guest_home(request):
    # Get or create a guest user
    guest_user, created = User.objects.get_or_create(username='guest')
    if created:
        guest_user.set_unusable_password()
        guest_user.save()
    login(request, guest_user)
    messages.info(request, 'You are now logged in as Guest.')
    return redirect('home')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                return redirect('home')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = AuthenticationForm()
    
    return render(request, 'auth/login.html', {'form': form})

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create user profile
            profile = UserProfile.objects.create(user=user)
            profile.save()
            # Award badge for first signup
            if not UserBadge.objects.filter(user=user, badge__name='Account Created').exists():
                badge, _ = Badge.objects.get_or_create(name='Account Created', defaults={'description': 'Created an account', 'icon': 'fa-user-plus'})
                UserBadge.objects.create(user=user, badge=badge)
            messages.success(request, f'Account created successfully! Welcome, {user.username}!')
            return redirect('home')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserCreationForm()
    
    return render(request, 'auth/signup.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')

def about_view(request):
    return render(request, 'pages/about.html')

def semesters_view(request):
    return render(request, 'pages/semesters.html')

def community_view(request):
    return render(request, 'pages/community.html')

def contact_view(request):
    return render(request, 'pages/contact.html')

def semester1_view(request):
    return render(request, 'pages/semester1.html')

def subject_detail_view(request, slug):
    subject = get_object_or_404(Subject, slug=slug)
    notes = Note.objects.filter(subject=subject)
    books = Book.objects.filter(subject=subject)
    past_questions = PastQuestion.objects.filter(subject=subject)
    practicals = Practical.objects.filter(subject=subject)
    
    return render(request, 'pages/subject_detail.html', {
        'subject': subject,
        'notes': notes,
        'books': books,
        'past_questions': past_questions,
        'practicals': practicals,
    })

def search_view(request):
    return render(request, 'search.html')

def ask_ai_view(request):
    return render(request, 'ask_ai.html')

def ai_assistant_view(request):
    return render(request, 'pages/ai_assistant.html')

# AI API Views
@csrf_exempt
@require_http_methods(["POST"])
def ai_chat_api(request):
    logger.info("ai_chat_api called")
    """API endpoint for AI chat interactions"""
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        conversation_id = data.get('conversation_id')
        
        if not user_message:
            return JsonResponse({'error': 'Message is required'}, status=400)
        
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Authentication required'}, status=401)
        
        # Generate AI response
        ai_service = AIService()
        result = ai_service.generate_response(
            user_message=user_message,
            conversation_id=conversation_id,
            user_id=request.user.id
        )
        
        return JsonResponse(result)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["GET"])
def ai_conversations_api(request):
    """API endpoint to get user's conversations"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    try:
        ai_service = AIService()
        conversations = ai_service.search_conversations(
            user_id=request.user.id,
            query=request.GET.get('query')
        )
        
        return JsonResponse({'conversations': conversations})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_http_methods(["GET"])
def ai_conversation_messages_api(request, conversation_id):
    """API endpoint to get messages from a specific conversation"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    try:
        conversation = AIConversation.objects.get(
            id=conversation_id, 
            user=request.user
        )
        
        messages = conversation.messages.all().values(
            'id', 'message_type', 'content', 'timestamp'
        )
        
        return JsonResponse({
            'conversation_id': conversation_id,
            'title': conversation.title,
            'messages': list(messages)
        })
        
    except AIConversation.DoesNotExist:
        return JsonResponse({'error': 'Conversation not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["DELETE"])
def ai_delete_conversation_api(request, conversation_id):
    """API endpoint to delete a conversation"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    try:
        ai_service = AIService()
        success = ai_service.delete_conversation(conversation_id, request.user.id)
        
        if success:
            return JsonResponse({'message': 'Conversation deleted successfully'})
        else:
            return JsonResponse({'error': 'Conversation not found'}, status=404)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# AI Training Views


def user_profile_view(request):
    if not request.user.is_authenticated:
        return redirect('login')
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    badges = UserBadge.objects.filter(user=request.user).select_related('badge')
    goals = StudyGoal.objects.filter(user=request.user)
    friends = request.user.friendship_creator_set.filter(status='accepted').select_related('friend')
    # Add incoming friend requests (where current user is the 'friend' and status is 'pending')
    incoming_requests = request.user.friend_set.filter(status='pending').select_related('user')
    return render(request, 'user_profile.html', {
        'user': request.user,
        'profile': profile,
        'badges': badges,
        'goals': goals,
        'friends': friends,
        'incoming_requests': incoming_requests,
    })

def edit_profile_view(request):
    if not request.user.is_authenticated:
        return redirect('login')
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)
    return render(request, 'edit_profile.html', {'form': form})

def add_goal_view(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.method == 'POST':
        form = StudyGoalForm(request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.user = request.user
            goal.save()
            messages.success(request, 'Study goal added!')
            return redirect('profile')
    else:
        form = StudyGoalForm()
    return render(request, 'add_goal.html', {'form': form})

def edit_goal_view(request, goal_id):
    if not request.user.is_authenticated:
        return redirect('login')
    goal = get_object_or_404(StudyGoal, id=goal_id, user=request.user)
    if request.method == 'POST':
        form = StudyGoalForm(request.POST, instance=goal)
        if form.is_valid():
            form.save()
            messages.success(request, 'Study goal updated!')
            return redirect('profile')
    else:
        form = StudyGoalForm(instance=goal)
    return render(request, 'edit_goal.html', {'form': form, 'goal': goal})

def send_friend_request_view(request, user_id):
    if not request.user.is_authenticated:
        return redirect('login')
    from django.contrib.auth.models import User
    friend = get_object_or_404(User, id=user_id)
    if friend != request.user and not Friendship.objects.filter(user=request.user, friend=friend).exists():
        Friendship.objects.create(user=request.user, friend=friend, status='pending')
        messages.success(request, f'Friend request sent to {friend.username}!')
    return redirect('profile')

def accept_friend_request_view(request, friendship_id):
    if not request.user.is_authenticated:
        return redirect('login')
    friendship = get_object_or_404(Friendship, id=friendship_id, friend=request.user, status='pending')
    friendship.status = 'accepted'
    friendship.save()
    messages.success(request, f'Friend request from {friendship.user.username} accepted!')
    return redirect('profile')

def decline_friend_request_view(request, friendship_id):
    if not request.user.is_authenticated:
        return redirect('login')
    friendship = get_object_or_404(Friendship, id=friendship_id, friend=request.user, status='pending')
    friendship.status = 'declined'
    friendship.save()
    messages.info(request, f'Friend request from {friendship.user.username} declined.')
    return redirect('profile')

def remove_friend_view(request, friendship_id):
    if not request.user.is_authenticated:
        return redirect('login')
    friendship = get_object_or_404(Friendship, id=friendship_id)
    if friendship.user == request.user or friendship.friend == request.user:
        friendship.delete()
        messages.info(request, 'Friend removed.')
    return redirect('profile')



def semester_subjects_view(request, semester_id):
    from .models import Semester, Subject
    semester = get_object_or_404(Semester, id=semester_id)
    subjects = Subject.objects.filter(semester=semester)
    return render(request, 'pages/semester_subjects.html', {
        'semester': semester,
        'subjects': subjects,
    })

def entrance_view(request):
    return render(request, 'pages/entrance.html')

def lectures_view(request):
    return render(request, 'pages/lectures.html')

def mock_test_view(request):
    return render(request, 'pages/mock_test.html')

def books_view(request):
    return render(request, 'pages/books.html')


