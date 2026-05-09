from django.db import models

class ChatMessage(models.Model):
    ROLE_CHOICES = (
        ('user', 'User'),
        ('assistant', 'Assistant'),
    )

    LEVEL_CHOICES = (
        ('fresher', 'Fresher'),
        ('mid', 'Mid-level'),
        ('senior', 'Senior-level'),
    )

    session_id = models.CharField(max_length=100)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    type = models.CharField(max_length=50) 
    message = models.TextField()
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='fresher')
    created_at = models.DateTimeField(auto_now_add=True)