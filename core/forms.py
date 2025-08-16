from django import forms
from .models import UserProfile, StudyGoal, PastQuestion, Subject, Note, Book

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['full_name', 'profile_picture', 'theme', 'font_size', 'background', 'resume_link']
        widgets = {
            'theme': forms.Select(choices=UserProfile.THEME_CHOICES, attrs={'class': 'form-select'}),
            'font_size': forms.TextInput(attrs={'class': 'form-control'}),
            'background': forms.TextInput(attrs={'class': 'form-control'}),
            'resume_link': forms.URLInput(attrs={'class': 'form-control'}),
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_picture': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

class StudyGoalForm(forms.ModelForm):
    class Meta:
        model = StudyGoal
        fields = ['description', 'target_date', 'progress']
        widgets = {
            'description': forms.TextInput(attrs={'class': 'form-control'}),
            'target_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'progress': forms.NumberInput(attrs={'class': 'form-range', 'min': 0, 'max': 100}),
        }

class PastQuestionAdminForm(forms.ModelForm):
    class Meta:
        model = PastQuestion
        fields = ['subject', 'title', 'file', 'description']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class SyllabusAdminForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'semester', 'slug']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'semester': forms.Select(attrs={'class': 'form-select'}),
            'slug': forms.TextInput(attrs={'class': 'form-control'}),
        }

class NoteAdminForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ['subject', 'title', 'file', 'description']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class BookAdminForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['subject', 'title', 'file', 'description']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class PastQuestionSolutionForm(forms.ModelForm):
    class Meta:
        model = PastQuestion
        fields = ['subject', 'title', 'file', 'description']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        } 