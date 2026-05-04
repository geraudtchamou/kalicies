"""
Model mixins for common functionality
Note: These are plain Python classes, not Django models, to avoid MRO issues
"""
from django.db import models
from django.contrib.gis.db import models as gismodels
from datetime import datetime
import pytz


class TimestampMixin:
    """Adds created_at and updated_at fields to models"""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def get_created_at_formatted(self, timezone='UTC'):
        """Returns formatted creation date in specified timezone"""
        tz = pytz.timezone(timezone)
        return self.created_at.astimezone(tz).strftime('%d/%m/%Y %H:%M')


class GeoMixin:
    """Adds geographic functionality to models"""
    location = gismodels.PointField(null=True, blank=True, geography=True)
    location_accuracy = models.FloatField(null=True, blank=True, help_text="Accuracy in meters")
    location_timestamp = models.DateTimeField(null=True, blank=True)
    
    def update_location(self, latitude, longitude, accuracy=None):
        """Update location with coordinates and optional accuracy"""
        from django.contrib.gis.geos import Point
        self.location = Point(longitude, latitude)
        self.location_accuracy = accuracy
        self.location_timestamp = datetime.utcnow()
        self.save(update_fields=['location', 'location_accuracy', 'location_timestamp'])
