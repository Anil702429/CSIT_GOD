from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('guest/', views.guest_home, name='guest_home'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('about/', views.about_view, name='about'),
    path('semesters/', views.semesters_view, name='semesters'),
    path('community/', views.community_view, name='community'),
    path('contact/', views.contact_view, name='contact'),
    path('semester1/', views.semester1_view, name='semester1'),
    path('subject/<slug:slug>/', views.subject_detail_view, name='subject_detail'),
    path('search/', views.search_view, name='search'),
    path('ask-ai/', views.ask_ai_view, name='ask_ai'),
    path('ai-assistant/', views.ai_assistant_view, name='ai_assistant'),
    path('profile/', views.user_profile_view, name='profile'),
    path('edit-profile/', views.edit_profile_view, name='edit_profile'),
    path('add-goal/', views.add_goal_view, name='add_goal'),
    path('edit-goal/<int:goal_id>/', views.edit_goal_view, name='edit_goal'),
    path('send-friend-request/<int:user_id>/', views.send_friend_request_view, name='send_friend_request'),
    path('accept-friend-request/<int:friendship_id>/', views.accept_friend_request_view, name='accept_friend_request'),
    path('decline-friend-request/<int:friendship_id>/', views.decline_friend_request_view, name='decline_friend_request'),
    path('remove-friend/<int:friendship_id>/', views.remove_friend_view, name='remove_friend'),
    path('semester/<int:semester_id>/subjects/', views.semester_subjects_view, name='semester_subjects'),
    path('entrance/', views.entrance_view, name='entrance'),
    path('lectures/', views.lectures_view, name='lectures'),
    path('mock-test/', views.mock_test_view, name='mock_test'),
    path('books/', views.books_view, name='books'),
    
    # AI API Endpoints
    path('api/ai/chat/', views.ai_chat_api, name='ai_chat_api'),
    path('api/ai/conversations/', views.ai_conversations_api, name='ai_conversations_api'),
    path('api/ai/conversations/<int:conversation_id>/messages/', views.ai_conversation_messages_api, name='ai_conversation_messages_api'),
    path('api/ai/conversations/<int:conversation_id>/delete/', views.ai_delete_conversation_api, name='ai_delete_conversation_api'),
]