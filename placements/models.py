from django.db import models
from django.conf import settings
from django.db.models import Avg, Count
import os


def acceptance_letter_path(instance, filename):
    """Store acceptance letters in media/acceptance_letters/student_id/"""
    ext = filename.split('.')[-1]
    new_filename = f"letter_{instance.student_id}_{instance.year}.{ext}"
    return os.path.join('acceptance_letters', str(instance.student_id), new_filename)


class Company(models.Model):
    name = models.CharField(max_length=200, unique=True)
    location = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Companies"
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def verified_placements(self):
        return self.placements.filter(status='confirmed')

    @property
    def average_rating(self):
        result = self.verified_placements.aggregate(avg=Avg('rating'))
        return round(result['avg'] or 0, 2)

    @property
    def review_count(self):
        return self.verified_placements.count()

    def bayesian_score(self, m=5, C=None):
        if C is None:
            C = Placement.objects.filter(status='confirmed').aggregate(avg=Avg('rating'))['avg'] or 3.0
        v = self.review_count
        R = self.average_rating
        if v == 0:
            return 0
        score = (v / (v + m)) * R + (m / (v + m)) * C
        return round(score, 3)


class Placement(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('rejected', 'Rejected'),
    )

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='placements'
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='placements'
    )
    role = models.CharField(max_length=150, help_text="Job title / Position held")
    year = models.PositiveIntegerField(help_text="Year of industrial attachment")
    course = models.CharField(max_length=100)
    level = models.CharField(max_length=20)
    department = models.CharField(max_length=100)
    allowance = models.CharField(max_length=100, blank=True, null=True, help_text="e.g. ₦30,000 or Unpaid")
    how_secured = models.CharField(
        max_length=200,
        help_text="How the student got the placement"
    )
    rating = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Rating from 1 to 5"
    )
    experience_note = models.TextField(help_text="Short note about the experience")

    # NEW FIELD
    acceptance_letter = models.FileField(
        upload_to=acceptance_letter_path,
        blank=True,
        null=True,
        help_text="Upload acceptance letter (PDF, JPG, or PNG)"
    )

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    coordinator_comment = models.TextField(blank=True, null=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='reviewed_placements'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student.username} @ {self.company.name} ({self.year}) - {self.status}"

    def filename(self):
        if self.acceptance_letter:
            return os.path.basename(self.acceptance_letter.name)
        return None


class Report(models.Model):
    placement = models.ForeignKey(Placement, on_delete=models.CASCADE, related_name='reports')
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reason = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Report on {self.placement} by {self.reported_by.username}"