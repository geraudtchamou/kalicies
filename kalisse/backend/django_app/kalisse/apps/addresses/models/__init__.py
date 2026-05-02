"""
Digital Address models for Kalisse application
Supports Plus Code generation, short IDs, and enrichment data
"""
from django.db import models
from django.contrib.gis.db import models as gismodels
from kalisse.apps.users.models.mixins import TimestampMixin, GeoMixin
import random
import string

class DigitalAddress(models.Model):
    """
    Represents a digital address with Plus Code and short ID
    """
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('deleted', 'Deleted'),
    ]
    
    owner = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='addresses'
    )
    plus_code = models.CharField(max_length=20, unique=True, db_index=True)
    short_id = models.CharField(max_length=10, unique=True, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Enrichment data
    description = models.TextField(blank=True)
    photos = models.JSONField(default=list, blank=True, help_text="List of photo URLs")
    voice_instructions = models.JSONField(default=list, blank=True, help_text="List of audio file URLs")
    landmarks = models.TextField(blank=True, help_text="Nearby landmarks description")
    
    # Geographic fields (from GeoMixin)
    location = gismodels.PointField(null=True, blank=True, geography=True)
    location_accuracy = models.FloatField(null=True, blank=True, help_text="Accuracy in meters")
    location_timestamp = models.DateTimeField(null=True, blank=True)
    
    # Timestamp fields (from TimestampMixin)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Metadata
    address_type = models.CharField(
        max_length=20,
        choices=[
            ('residential', 'Residential'),
            ('commercial', 'Commercial'),
            ('public', 'Public'),
            ('other', 'Other'),
        ],
        default='residential'
    )
    visibility = models.CharField(
        max_length=20,
        choices=[
            ('public', 'Public'),
            ('private', 'Private'),
            ('shared', 'Shared'),
        ],
        default='private'
    )
    
    class Meta:
        db_table = 'addresses_digital'
        verbose_name = 'Digital Address'
        verbose_name_plural = 'Digital Addresses'
        indexes = [
            models.Index(fields=['plus_code']),
            models.Index(fields=['short_id']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.short_id} - {self.plus_code}"
    
    @classmethod
    def generate_short_id(cls, length=8):
        """Generate a unique short ID"""
        chars = string.ascii_uppercase + string.digits
        while True:
            short_id = ''.join(random.choices(chars, k=length))
            if not cls.objects.filter(short_id=short_id).exists():
                return short_id
    
    @classmethod
    def generate_plus_code(cls, latitude, longitude):
        """
        Generate Open Location Code (Plus Code) from coordinates
        Simplified implementation - use openlocationcode library in production
        """
        # This is a placeholder - use proper Plus Code library
        lat_str = f"{latitude:.7f}".replace('.', '').replace('-', '')[:10]
        lng_str = f"{longitude:.7f}".replace('.', '').replace('-', '')[:10]
        return f"{lat_str}{lng_str}"


class AddressShare(models.Model):
    """
    Tracks sharing of digital addresses
    """
    address = models.ForeignKey(
        DigitalAddress,
        on_delete=models.CASCADE,
        related_name='shares'
    )
    shared_by = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='address_shares'
    )
    shared_via = models.CharField(
        max_length=20,
        choices=[
            ('link', 'Link'),
            ('qr_code', 'QR Code'),
            ('whatsapp', 'WhatsApp'),
            ('sms', 'SMS'),
            ('email', 'Email'),
        ]
    )
    share_count = models.IntegerField(default=1)
    last_shared_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'addresses_shares'
        verbose_name = 'Address Share'
        verbose_name_plural = 'Address Shares'
