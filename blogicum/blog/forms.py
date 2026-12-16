from django import forms
from django.contrib.auth import get_user_model

from .models import Comment, Post


class PostForm(forms.ModelForm):
    """Edit information controlled by the author."""

    class Meta:
        model = Post
        fields = ('title', 'text', 'pub_date', 'location', 'category', 'image')
        widgets = {
            'pub_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'},
            ),
        }


class CommentForm(forms.ModelForm):
    """Accept an entry's comment text."""

    class Meta:
        model = Comment
        fields = ('text',)


class ProfileForm(forms.ModelForm):
    """Edit the user's own public profile and email."""

    class Meta:
        model = get_user_model()
        fields = ('username', 'first_name', 'last_name', 'email')
