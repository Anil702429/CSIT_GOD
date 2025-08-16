from django.contrib import admin
from .models import Subject, Note, Book, PastQuestion, PastQuestionSolution, Practical, PDFChunk, AITrainingSession, AIConversation, AIMessage, Semester

class PastQuestionSolutionInline(admin.TabularInline):
    model = PastQuestionSolution
    extra = 1

class PastQuestionAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject', 'semester', 'uploaded_at']
    list_filter = ['semester', 'subject', 'uploaded_at']
    search_fields = ['title', 'description', 'subject__name']
    readonly_fields = ['uploaded_at']
    inlines = [PastQuestionSolutionInline]

class SemesterAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']

class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'semester', 'slug']
    list_filter = ['semester']
    search_fields = ['name', 'code', 'description']
    prepopulated_fields = {'slug': ('name',)}

class PDFChunkInline(admin.TabularInline):
    model = PDFChunk
    extra = 0
    readonly_fields = ['created_at']
    fields = ['content', 'page_number', 'chunk_index', 'created_at']

class BookAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject', 'semester', 'is_processed', 'processing_status', 'uploaded_at']
    list_filter = ['is_processed', 'processing_status', 'semester', 'subject']
    search_fields = ['title', 'description']
    inlines = [PDFChunkInline]
    readonly_fields = ['uploaded_at']

class AITrainingSessionAdmin(admin.ModelAdmin):
    list_display = ['title', 'status', 'total_chunks_processed', 'total_embeddings_created', 'started_at', 'completed_at', 'created_by']
    list_filter = ['status', 'started_at', 'created_by']
    search_fields = ['title', 'description']
    readonly_fields = ['started_at', 'completed_at', 'total_chunks_processed', 'total_embeddings_created']
    filter_horizontal = ['books']

class AIMessageInline(admin.TabularInline):
    model = AIMessage
    extra = 0
    readonly_fields = ['timestamp']
    fields = ['message_type', 'content', 'timestamp']

class AIConversationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'title']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [AIMessageInline]

class AIMessageAdmin(admin.ModelAdmin):
    list_display = ['conversation', 'message_type', 'timestamp']
    list_filter = ['message_type', 'timestamp']
    search_fields = ['content', 'conversation__title']
    readonly_fields = ['timestamp']
    filter_horizontal = ['used_sources']

class PDFChunkAdmin(admin.ModelAdmin):
    list_display = ['book', 'page_number', 'chunk_index', 'created_at']
    list_filter = ['book', 'page_number', 'created_at']
    search_fields = ['content', 'book__title']
    readonly_fields = ['created_at']

admin.site.register(Semester, SemesterAdmin)
admin.site.register(Subject, SubjectAdmin)
class NoteAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject', 'semester', 'uploaded_at']
    list_filter = ['semester', 'subject', 'uploaded_at']
    search_fields = ['title', 'description', 'subject__name']
    readonly_fields = ['uploaded_at']

admin.site.register(Note, NoteAdmin)
admin.site.register(Book, BookAdmin)
admin.site.register(PastQuestion, PastQuestionAdmin)
class PracticalAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject', 'uploaded_at']
    list_filter = ['subject', 'uploaded_at']
    search_fields = ['title', 'description', 'subject__name']
    readonly_fields = ['uploaded_at']

admin.site.register(Practical, PracticalAdmin)
admin.site.register(PDFChunk, PDFChunkAdmin)
admin.site.register(AITrainingSession, AITrainingSessionAdmin)
admin.site.register(AIConversation, AIConversationAdmin)
admin.site.register(AIMessage, AIMessageAdmin)

# Viva model registration (if model exists)
