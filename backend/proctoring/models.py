from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    is_student = models.BooleanField(default=True)
    is_instructor = models.BooleanField(default=False)

    def __str__(self):
        return self.username


class Exam(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_exams')

    def __str__(self):
        return self.title


class ExamSession(models.Model):
    STATUS_CHOICES = [
        ('running', 'Running'),
        ('completed', 'Completed'),
    ]
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sessions')
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='sessions')
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='running')

    def __str__(self):
        return f"{self.student.username} - {self.exam.title}"


class ProctorEvent(models.Model):
    EVENT_TYPES = [
        ('FACE_MISSING', 'Face Missing'),
        ('MULTIPLE_PERSONS', 'Multiple Persons'),
        ('PHONE_DETECTED', 'Phone Detected'),
        ('OTHER', 'Other'),
    ]

    session = models.ForeignKey(ExamSession, on_delete=models.CASCADE, related_name='events')
    timestamp = models.DateTimeField(auto_now_add=True)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    confidence = models.FloatField(default=0.0)
    details = models.TextField(blank=True)
    frame = models.ImageField(upload_to='events/', null=True, blank=True)

    def __str__(self):
        return f"{self.event_type} ({self.session})"
