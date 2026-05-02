"""
Studio models for Kalisse application
Supports map management, styling, and advanced editing tools
"""
from django.db import models
from django.contrib.gis.db import models as gismodels
from kalisse.apps.users.models.mixins import TimestampMixin


class MapProject(models.Model, TimestampMixin):
    """
    Represents a cartographic project in the Studio
    """
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    owner = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='map_projects'
    )
    organization = models.ForeignKey(
        'enterprise.Organization',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='map_projects'
    )
    
    # Geographic bounds
    bounds = gismodels.PolygonField(null=True, blank=True, geography=True)
    center_point = gismodels.PointField(null=True, blank=True, geography=True)
    zoom_level = models.IntegerField(default=12)
    
    # Styling configuration
    base_map = models.CharField(
        max_length=50,
        default='osm',
        choices=[
            ('osm', 'OpenStreetMap'),
            ('satellite', 'Satellite'),
            ('hybrid', 'Hybrid'),
            ('terrain', 'Terrain'),
            ('dark', 'Dark Mode'),
        ]
    )
    style_config = models.JSONField(default=dict, help_text="Map styling configuration")
    
    class Meta:
        db_table = 'studio_map_projects'
        verbose_name = 'Map Project'
        verbose_name_plural = 'Map Projects'
    
    def __str__(self):
        return self.name


class MapLayer(models.Model, TimestampMixin):
    """
    Individual layers within a map project
    """
    TYPE_CHOICES = [
        ('paths', 'Paths'),
        ('markers', 'Markers'),
        ('polygons', 'Polygons'),
        ('heatmaps', 'Heatmaps'),
        ('clustering', 'Clustering'),
    ]
    
    project = models.ForeignKey(
        MapProject,
        on_delete=models.CASCADE,
        related_name='layers'
    )
    name = models.CharField(max_length=200)
    layer_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    
    # Layer data
    features = models.JSONField(default=list, help_text="GeoJSON features")
    
    # Styling
    style = models.JSONField(default=dict, help_text="Layer-specific styling")
    visible = models.BooleanField(default=True)
    opacity = models.FloatField(default=1.0)
    
    # Ordering
    z_index = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'studio_map_layers'
        verbose_name = 'Map Layer'
        verbose_name_plural = 'Map Layers'
        ordering = ['z_index']
    
    def __str__(self):
        return f"{self.project.name} - {self.name}"


class MergedPath(models.Model, TimestampMixin):
    """
    Represents merged paths from multiple agents
    """
    project = models.ForeignKey(
        MapProject,
        on_delete=models.CASCADE,
        related_name='merged_paths'
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Source tracks
    source_tracks = models.JSONField(default=list, help_text="References to source field tracks")
    
    # Merged geometry
    merged_geometry = gismodels.LineStringField(geography=True)
    
    # Merge settings
    merge_algorithm = models.CharField(
        max_length=50,
        default='average',
        choices=[
            ('average', 'Average'),
            ('median', 'Median'),
            ('weighted', 'Weighted Average'),
            ('simplified', 'Simplified'),
        ]
    )
    smoothing_applied = models.BooleanField(default=False)
    simplification_tolerance = models.FloatField(null=True, blank=True)
    
    class Meta:
        db_table = 'studio_merged_paths'
        verbose_name = 'Merged Path'
        verbose_name_plural = 'Merged Paths'
    
    def __str__(self):
        return self.name


class MapAnnotation(models.Model, TimestampMixin):
    """
    Comments and annotations on maps (collaborative feature)
    """
    TYPE_CHOICES = [
        ('comment', 'Comment'),
        ('note', 'Note'),
        ('issue', 'Issue'),
        ('suggestion', 'Suggestion'),
    ]
    
    layer = models.ForeignKey(
        MapLayer,
        on_delete=models.CASCADE,
        related_name='annotations'
    )
    author = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='map_annotations'
    )
    
    annotation_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    content = models.TextField()
    
    # Position
    location = gismodels.PointField(null=True, blank=True, geography=True)
    feature_id = models.CharField(max_length=100, blank=True, help_text="ID of annotated feature")
    
    # Threading
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies'
    )
    
    # Status
    is_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_annotations'
    )
    
    class Meta:
        db_table = 'studio_map_annotations'
        verbose_name = 'Map Annotation'
        verbose_name_plural = 'Map Annotations'
    
    def __str__(self):
        return f"{self.get_annotation_type_display()} by {self.author.username}"
