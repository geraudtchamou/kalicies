"""
Sharing models for Kalisse application
Supports advanced sharing with access control, expiration, and collaboration
"""
from django.db import models
from django.contrib.gis.db import models as gismodels
from kalisse.apps.users.models.mixins import TimestampMixin
import uuid


class ShareableResource(models.Model, TimestampMixin):
    """
    Abstract model for resources that can be shared
    """
    RESOURCE_TYPE_CHOICES = [
        ('map', 'Map'),
        ('path', 'Path'),
        ('address', 'Address'),
        ('mission', 'Mission'),
        ('dashboard', 'Dashboard'),
    ]
    
    resource_id = models.CharField(max_length=100, help_text="ID of the resource being shared")
    resource_type = models.CharField(max_length=20, choices=RESOURCE_TYPE_CHOICES)
    owner = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='owned_resources'
    )
    
    class Meta:
        db_table = 'sharing_shareable_resources'
        verbose_name = 'Shareable Resource'
        verbose_name_plural = 'Shareable Resources'
    
    def __str__(self):
        return f"{self.get_resource_type_display()} - {self.resource_id}"


class AccessGrant(models.Model, TimestampMixin):
    """
    Grants access to a shareable resource
    Supports temporary and permanent access with role-based permissions
    """
    PERMISSION_CHOICES = [
        ('read', 'Read Only'),
        ('edit', 'Edit'),
        ('admin', 'Administration'),
    ]
    
    GRANT_TYPE_CHOICES = [
        ('user', 'Specific User'),
        ('team', 'Team'),
        ('link', 'Shareable Link'),
    ]
    
    resource = models.ForeignKey(
        ShareableResource,
        on_delete=models.CASCADE,
        related_name='access_grants'
    )
    
    grant_type = models.CharField(max_length=20, choices=GRANT_TYPE_CHOICES)
    granted_to_user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='received_grants'
    )
    granted_to_team = models.ForeignKey(
        'enterprise.Team',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='received_grants'
    )
    
    permission = models.CharField(max_length=20, choices=PERMISSION_CHOICES, default='read')
    
    # Temporal controls
    is_temporary = models.BooleanField(default=False)
    expires_at = models.DateTimeField(null=True, blank=True)
    activated_at = models.DateTimeField(null=True, blank=True)
    
    # Link-based sharing
    share_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    max_uses = models.IntegerField(null=True, blank=True, help_text="Maximum number of times link can be used")
    use_count = models.IntegerField(default=0)
    
    # Metadata
    granted_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='granted_permissions'
    )
    message = models.TextField(blank=True, help_text="Optional message with the share")
    
    class Meta:
        db_table = 'sharing_access_grants'
        verbose_name = 'Access Grant'
        verbose_name_plural = 'Access Grants'
        indexes = [
            models.Index(fields=['share_token']),
            models.Index(fields=['expires_at']),
            models.Index(fields=['resource', 'grant_type']),
        ]
    
    def __str__(self):
        if self.grant_type == 'user':
            return f"{self.resource} -> {self.granted_to_user.username} ({self.permission})"
        elif self.grant_type == 'team':
            return f"{self.resource} -> {self.granted_to_team.name} ({self.permission})"
        else:
            return f"{self.resource} -> Link ({self.permission})"
    
    def is_expired(self):
        """Check if the grant has expired"""
        if not self.is_temporary or not self.expires_at:
            return False
        from django.utils import timezone
        return timezone.now() > self.expires_at
    
    def is_active(self):
        """Check if the grant is currently active"""
        if self.is_expired():
            return False
        if self.max_uses and self.use_count >= self.max_uses:
            return False
        return True


class AccessLog(models.Model):
    """
    Logs all access attempts to shared resources
    Provides audit trail and traceability
    """
    ACTION_CHOICES = [
        ('view', 'View'),
        ('edit', 'Edit'),
        ('download', 'Download'),
        ('share', 'Share'),
        ('revoke', 'Revoke'),
        ('expired', 'Expired Access Attempt'),
    ]
    
    grant = models.ForeignKey(
        AccessGrant,
        on_delete=models.CASCADE,
        related_name='access_logs',
        null=True,
        blank=True
    )
    resource = models.ForeignKey(
        ShareableResource,
        on_delete=models.CASCADE,
        related_name='access_logs'
    )
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='access_log_entries'
    )
    
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # Additional context
    metadata = models.JSONField(default=dict, blank=True)
    success = models.BooleanField(default=True)
    failure_reason = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sharing_access_logs'
        verbose_name = 'Access Log'
        verbose_name_plural = 'Access Logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['resource', 'action', 'created_at']),
            models.Index(fields=['user', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.action} on {self.resource} by {self.user or 'anonymous'}"


class CollaborationSession(models.Model, TimestampMixin):
    """
    Real-time collaboration sessions for multi-user editing
    """
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('ended', 'Ended'),
        ('timeout', 'Timed Out'),
    ]
    
    resource = models.ForeignKey(
        ShareableResource,
        on_delete=models.CASCADE,
        related_name='collaboration_sessions'
    )
    initiator = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='initiated_collaborations'
    )
    participants = models.ManyToManyField(
        'users.User',
        related_name='collaboration_sessions',
        blank=True
    )
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    # WebSocket channel info
    channel_name = models.CharField(max_length=200, unique=True)
    
    class Meta:
        db_table = 'sharing_collaboration_sessions'
        verbose_name = 'Collaboration Session'
        verbose_name_plural = 'Collaboration Sessions'
    
    def __str__(self):
        return f"Collaboration on {self.resource} ({self.get_status_display()})"
