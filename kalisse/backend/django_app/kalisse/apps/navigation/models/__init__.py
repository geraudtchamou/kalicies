"""
Navigation models for Kalisse application
Supports guided navigation, recorded paths, and offline navigation
"""
from django.db import models
from django.contrib.gis.db import models as gismodels
from kalisse.apps.users.models.mixins import TimestampMixin, GeoMixin


class GuidedPath(models.Model, TimestampMixin):
    """
    Represents a recorded path that can be used for guided navigation
    Can be created from field operations or manually recorded
    """
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]
    
    VISIBILITY_CHOICES = [
        ('private', 'Private'),
        ('shared', 'Shared'),
        ('public', 'Public'),
    ]
    
    creator = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='guided_paths'
    )
    organization = models.ForeignKey(
        'enterprise.Organization',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='guided_paths'
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default='private')
    
    # Path metadata
    start_point = gismodels.PointField(geography=True)
    end_point = gismodels.PointField(geography=True)
    total_distance = models.FloatField(help_text="Distance in meters")
    estimated_duration = models.IntegerField(help_text="Estimated duration in seconds", null=True, blank=True)
    
    # Navigation aids
    waypoints = models.JSONField(default=list, help_text="List of waypoints with instructions")
    voice_instructions = models.JSONField(default=list, blank=True)
    visual_landmarks = models.JSONField(default=list, blank=True, help_text="Photos of landmarks along the path")
    
    # Statistics
    usage_count = models.IntegerField(default=0)
    success_rate = models.FloatField(null=True, blank=True, help_text="Percentage of successful completions")
    
    class Meta:
        db_table = 'navigation_guided_paths'
        verbose_name = 'Guided Path'
        verbose_name_plural = 'Guided Paths'
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['visibility']),
            models.Index(fields=['creator']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"


class PathRecording(models.Model, TimestampMixin):
    """
    Individual GPS recording that makes up a guided path
    """
    path = models.ForeignKey(
        GuidedPath,
        on_delete=models.CASCADE,
        related_name='recordings'
    )
    
    sequence_number = models.IntegerField()
    location = gismodels.PointField(geography=True)
    accuracy = models.FloatField(help_text="GPS accuracy in meters")
    timestamp = models.DateTimeField()
    
    # Optional enrichment at this point
    instruction_text = models.TextField(blank=True)
    instruction_audio = models.FileField(upload_to='navigation/audio/', null=True, blank=True)
    photo = models.ImageField(upload_to='navigation/photos/', null=True, blank=True)
    landmark_description = models.TextField(blank=True)
    
    class Meta:
        db_table = 'navigation_path_recordings'
        verbose_name = 'Path Recording'
        verbose_name_plural = 'Path Recordings'
        ordering = ['sequence_number']
        unique_together = [['path', 'sequence_number']]


class NavigationSession(models.Model, TimestampMixin):
    """
    Tracks a user's navigation session along a guided path
    """
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
        ('failed', 'Failed'),
    ]
    
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='navigation_sessions'
    )
    path = models.ForeignKey(
        GuidedPath,
        on_delete=models.CASCADE,
        related_name='sessions'
    )
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Progress tracking
    current_waypoint = models.IntegerField(default=0)
    progress_percentage = models.FloatField(default=0.0)
    
    # Track deviations
    deviation_events = models.JSONField(default=list, help_text="Times when user went off path")
    
    class Meta:
        db_table = 'navigation_sessions'
        verbose_name = 'Navigation Session'
        verbose_name_plural = 'Navigation Sessions'
    
    def __str__(self):
        return f"{self.user.username} - {self.path.title} ({self.get_status_display()})"
