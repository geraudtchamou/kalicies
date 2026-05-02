"""
User models for Kalisse application
Supports individuals, field agents, and enterprise users
"""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.contrib.gis.db import models as gismodels
from .mixins import TimestampMixin, GeoMixin

class User(AbstractUser):
    """
    Custom user model supporting multiple roles:
    - Individual users (address generation)
    - Field agents (data collection)
    - Enterprise users (dashboard access)
    - Administrators
    """
    ROLE_CHOICES = [
        ('individual', 'Individual'),
        ('field_agent', 'Field Agent'),
        ('enterprise', 'Enterprise'),
        ('admin', 'Administrator'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='individual')
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    organization = models.ForeignKey(
        'enterprise.Organization', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='users'
    )
    timezone = models.CharField(max_length=50, default='UTC')
    language = models.CharField(max_length=10, default='fr')
    is_verified = models.BooleanField(default=False)
    last_location = gismodels.PointField(null=True, blank=True, geography=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class UserProfile(models.Model):
    """
    Extended profile information for users
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(blank=True)
    default_address = models.ForeignKey(
        'addresses.DigitalAddress',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_profile'
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
