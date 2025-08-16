from django.db import models
from django.utils.text import slugify
from django.contrib.auth.models import User

# Try to import ChainedForeignKey, fallback to regular ForeignKey if not available
try:
    from smart_selects.db_fields import ChainedForeignKey
    SMART_SELECTS_AVAILABLE = True
except ImportError:
    from django.db.models import ForeignKey as ChainedForeignKey
    SMART_SELECTS_AVAILABLE = False

# Create your models here.

class Semester(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Subject(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, blank=True)  # Subject code, e.g., CSC109
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='subjects')
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField(blank=True)  # Course description

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

class Note(models.Model):
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, null=True, blank=True)
    subject = ChainedForeignKey(
        Subject,
        chained_field="semester" if SMART_SELECTS_AVAILABLE else None,
        chained_model_field="semester" if SMART_SELECTS_AVAILABLE else None,
        show_all=False if SMART_SELECTS_AVAILABLE else True,
        auto_choose=True if SMART_SELECTS_AVAILABLE else False,
        sort=True if SMART_SELECTS_AVAILABLE else False,
        on_delete=models.CASCADE,
        related_name='notes'
    )
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='notes/')
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

# Optional models
class Book(models.Model):
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, null=True, blank=True)
    subject = ChainedForeignKey(
        Subject,
        chained_field="semester" if SMART_SELECTS_AVAILABLE else None,
        chained_model_field="semester" if SMART_SELECTS_AVAILABLE else None,
        show_all=False if SMART_SELECTS_AVAILABLE else True,
        auto_choose=True if SMART_SELECTS_AVAILABLE else False,
        sort=True if SMART_SELECTS_AVAILABLE else False,
        on_delete=models.CASCADE,
        related_name='books'
    )
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='books/')
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_processed = models.BooleanField(default=False)  # Track if PDF has been processed for AI training
    processing_status = models.CharField(max_length=50, default='pending')  # pending, processing, completed, failed

    def __str__(self):
        return self.title

class Practical(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='practicals')
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='practicals/')
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class PastQuestion(models.Model):
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, null=True, blank=True)
    subject = ChainedForeignKey(
        Subject,
        chained_field="semester" if SMART_SELECTS_AVAILABLE else None,
        chained_model_field="semester" if SMART_SELECTS_AVAILABLE else None,
        show_all=False if SMART_SELECTS_AVAILABLE else True,
        auto_choose=True if SMART_SELECTS_AVAILABLE else False,
        sort=True if SMART_SELECTS_AVAILABLE else False,
        on_delete=models.CASCADE,
        related_name='pastquestions'
    )
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='pastquestions/')
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class PastQuestionSolution(models.Model):
    past_question = models.ForeignKey(PastQuestion, on_delete=models.CASCADE, related_name='solutions')
    answer_text = models.TextField(blank=True)
    answer_file = models.FileField(upload_to='solutions/', blank=True, null=True)

    def __str__(self):
        return f"Solution for {self.past_question.title}"

# AI Training Models
class PDFChunk(models.Model):
    """Stores processed chunks of PDF content for AI training"""
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='chunks')
    content = models.TextField()
    page_number = models.IntegerField()
    chunk_index = models.IntegerField()
    embedding = models.BinaryField(null=True, blank=True)  # Store vector embeddings
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['book', 'page_number', 'chunk_index']
    
    def __str__(self):
        return f"{self.book.title} - Page {self.page_number} Chunk {self.chunk_index}"

class AITrainingSession(models.Model):
    """Tracks AI training sessions and their results"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    books = models.ManyToManyField(Book, related_name='training_sessions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_chunks_processed = models.IntegerField(default=0)
    total_embeddings_created = models.IntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    def __str__(self):
        return f"{self.title} - {self.status}"

class AIConversation(models.Model):
    """Stores AI conversations for learning and improvement"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ai_conversations')
    title = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.title or 'Untitled'}"

class AIMessage(models.Model):
    """Individual messages in AI conversations"""
    MESSAGE_TYPES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
        ('system', 'System'),
    ]
    
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE, related_name='messages')
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    used_sources = models.ManyToManyField(PDFChunk, blank=True, related_name='referenced_in_messages')
    
    class Meta:
        ordering = ['timestamp']
    
    def __str__(self):
        return f"{self.conversation.title} - {self.message_type} - {self.timestamp}"

class UserProfile(models.Model):
    USER_ROLES = [
        ('Student', 'Student'),
        ('Admin', 'Admin'),
        ('Contributor', 'Contributor'),
    ]
    ACCOUNT_TYPES = [
        ('Email', 'Email'),
        ('Google', 'Google'),
        ('Facebook', 'Facebook'),
        ('Guest', 'Guest'),
    ]
    THEME_CHOICES = [
        ('light', 'Light'),
        ('dark', 'Dark'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=150, blank=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    role = models.CharField(max_length=20, choices=USER_ROLES, default='Student')
    semester = models.CharField(max_length=50, blank=True)
    year = models.CharField(max_length=50, blank=True)
    college_name = models.CharField(max_length=150, blank=True)
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES, default='Email')
    xp_points = models.IntegerField(default=0)
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default='light')
    font_size = models.CharField(max_length=10, default='medium')
    background = models.CharField(max_length=100, blank=True)
    uploads_count = models.IntegerField(default=0)
    likes_count = models.IntegerField(default=0)
    downloads_count = models.IntegerField(default=0)
    views_count = models.IntegerField(default=0)
    resume_link = models.URLField(blank=True)

    def __str__(self):
        return f"{self.user.username} Profile"

class Badge(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True)  # FontAwesome or image path

    def __str__(self):
        return self.name

class UserBadge(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE)
    date_awarded = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.badge.name}"

class StudyGoal(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    description = models.CharField(max_length=255)
    target_date = models.DateField()
    progress = models.IntegerField(default=0)  # percent

    def __str__(self):
        return f"{self.user.username} Goal: {self.description}"

class Friendship(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
    ]
    user = models.ForeignKey(User, related_name='friendship_creator_set', on_delete=models.CASCADE)
    friend = models.ForeignKey(User, related_name='friend_set', on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} & {self.friend.username} ({self.status})"
