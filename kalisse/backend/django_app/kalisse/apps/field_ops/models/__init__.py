"""
Field Operations models for Kalisse application
Supports path tracking, data collection, and offline operations
"""
from django.db import models
from django.contrib.gis.db import models as gismodels
from kalisse.apps.users.models.mixins import TimestampMixin, GeoMixin


class FieldMission(models.Model, TimestampMixin):
    """
    Represents a field mission or assignment for agents
    """
    STATUS_CHOICES = [
        ('planned', 'Planned'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    
    organization = models.ForeignKey(
        'enterprise.Organization',
        on_delete=models.CASCADE,
        related_name='missions'
    )
    assigned_to = models.ManyToManyField(
        'users.User',
        related_name='assigned_missions',
        blank=True
    )
    supervisor = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='supervised_missions'
    )
    
    # Geographic scope
    area_of_interest = gismodels.PolygonField(null=True, blank=True, geography=True)
    waypoints = models.JSONField(default=list, help_text="List of target locations")
    
    # Timing
    planned_start = models.DateTimeField(null=True, blank=True)
    planned_end = models.DateTimeField(null=True, blank=True)
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'field_ops_missions'
        verbose_name = 'Field Mission'
        verbose_name_plural = 'Field Missions'
    
    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"


class FieldTrack(models.Model, TimestampMixin):
    """
    GPS track recording during field operations
    """
    mission = models.ForeignKey(
        FieldMission,
        on_delete=models.CASCADE,
        related_name='tracks'
    )
    agent = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='field_tracks'
    )
    
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    total_distance = models.FloatField(default=0.0, help_text="Distance in meters")
    track_data = models.JSONField(default=list, help_text="Array of GPS points with timestamps")
    
    class Meta:
        db_table = 'field_ops_tracks'
        verbose_name = 'Field Track'
        verbose_name_plural = 'Field Tracks'
    
    def __str__(self):
        return f"{self.agent.username} - {self.started_at.strftime('%Y-%m-%d %H:%M')}"


class FieldDataCollection(models.Model, TimestampMixin, GeoMixin):
    """
    Data collected during field operations
    Supports quantitative forms and qualitative notes
    """
    TYPE_CHOICES = [
        ('survey', 'Survey'),
        ('inspection', 'Inspection'),
        ('verification', 'Verification'),
        ('collection', 'Data Collection'),
        ('other', 'Other'),
    ]
    
    mission = models.ForeignKey(
        FieldMission,
        on_delete=models.CASCADE,
        related_name='data_collections'
    )
    collector = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='data_collections'
    )
    
    collection_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    form_data = models.JSONField(default=dict, help_text="Form responses")
    notes = models.TextField(blank=True)
    
    # Multimedia attachments
    photos = models.JSONField(default=list, blank=True)
    audio_recordings = models.JSONField(default=list, blank=True)
    
    # Verification
    requires_verification = models.BooleanField(default=False)
    verified_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_collections'
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Offline sync tracking
    is_synced = models.BooleanField(default=True)
    local_id = models.CharField(max_length=50, null=True, blank=True, help_text="Local ID for offline records")
    
    class Meta:
        db_table = 'field_ops_data_collections'
        verbose_name = 'Field Data Collection'
        verbose_name_plural = 'Field Data Collections'
    
    def __str__(self):
        return f"{self.get_collection_type_display()} - {self.created_at.strftime('%Y-%m-%d')}"


class FieldProof(models.Model, TimestampMixin, GeoMixin):
    """
    Proof of presence/visit (geofencing, selfie, signature)
    """
    PROOF_TYPE_CHOICES = [
        ('geofence', 'Geofence Entry/Exit'),
        ('selfie', 'Selfie'),
        ('signature', 'Signature'),
        ('qr_scan', 'QR Code Scan'),
        ('beacon', 'Bluetooth Beacon'),
    ]
    
    collection = models.ForeignKey(
        FieldDataCollection,
        on_delete=models.CASCADE,
        related_name='proofs'
    )
    proof_type = models.CharField(max_length=20, choices=PROOF_TYPE_CHOICES)
    
    # Content based on proof type
    photo = models.ImageField(upload_to='field_ops/proofs/', null=True, blank=True)
    signature_data = models.TextField(blank=True, help_text="Base64 encoded signature")
    geofence_event = models.JSONField(null=True, blank=True, help_text="Geofence entry/exit details")
    qr_code_data = models.CharField(max_length=500, blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    confidence_score = models.FloatField(null=True, blank=True, help_text="Confidence in proof validity")
    
    class Meta:
        db_table = 'field_ops_proofs'
        verbose_name = 'Field Proof'
        verbose_name_plural = 'Field Proofs'
    
    def __str__(self):
        return f"{self.get_proof_type_display()} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
