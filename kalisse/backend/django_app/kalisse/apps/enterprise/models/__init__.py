"""
Enterprise models for Kalisse application
Supports organizations, teams, and dashboard supervision
"""
from django.db import models
from django.contrib.gis.db import models as gismodels
from kalisse.apps.users.models.mixins import TimestampMixin


class Organization(models.Model, TimestampMixin):
    """
    Represents an enterprise organization
    """
    SIZE_CHOICES = [
        ('startup', 'Startup (1-50)'),
        ('sme', 'SME (51-250)'),
        ('large', 'Large (251-1000)'),
        ('enterprise', 'Enterprise (1000+)'),
    ]
    
    INDUSTRY_CHOICES = [
        ('logistics', 'Logistics & Delivery'),
        ('utilities', 'Utilities'),
        ('telecom', 'Telecommunications'),
        ('healthcare', 'Healthcare'),
        ('finance', 'Financial Services'),
        ('government', 'Government'),
        ('ngo', 'NGO/Non-Profit'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    size = models.CharField(max_length=20, choices=SIZE_CHOICES, default='sme')
    industry = models.CharField(max_length=30, choices=INDUSTRY_CHOICES, default='logistics')
    
    # Contact information
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    website = models.URLField(blank=True)
    address = models.TextField(blank=True)
    
    # Subscription
    subscription_plan = models.CharField(
        max_length=30,
        default='free',
        choices=[
            ('free', 'Free'),
            ('starter', 'Starter'),
            ('professional', 'Professional'),
            ('enterprise', 'Enterprise'),
        ]
    )
    subscription_status = models.CharField(
        max_length=20,
        default='active',
        choices=[
            ('trial', 'Trial'),
            ('active', 'Active'),
            ('suspended', 'Suspended'),
            ('cancelled', 'Cancelled'),
        ]
    )
    subscription_expires_at = models.DateTimeField(null=True, blank=True)
    
    # Settings
    settings = models.JSONField(default=dict, help_text="Organization-specific settings")
    
    class Meta:
        db_table = 'enterprise_organizations'
        verbose_name = 'Organization'
        verbose_name_plural = 'Organizations'
    
    def __str__(self):
        return self.name


class Team(models.Model, TimestampMixin):
    """
    Teams within an organization
    """
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='teams'
    )
    manager = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='managed_teams'
    )
    members = models.ManyToManyField(
        'users.User',
        related_name='teams',
        blank=True
    )
    
    class Meta:
        db_table = 'enterprise_teams'
        verbose_name = 'Team'
        verbose_name_plural = 'Teams'
        unique_together = [['organization', 'name']]
    
    def __str__(self):
        return f"{self.organization.name} - {self.name}"


class DashboardWidget(models.Model, TimestampMixin):
    """
    Configurable widgets for enterprise dashboards
    """
    WIDGET_TYPE_CHOICES = [
        ('map_view', 'Map View'),
        ('agent_tracker', 'Agent Tracker'),
        ('metrics_chart', 'Metrics Chart'),
        ('activity_feed', 'Activity Feed'),
        ('alerts', 'Alerts'),
        ('custom', 'Custom'),
    ]
    
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='dashboard_widgets'
    )
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='created_widgets'
    )
    
    name = models.CharField(max_length=200)
    widget_type = models.CharField(max_length=30, choices=WIDGET_TYPE_CHOICES)
    
    # Configuration
    config = models.JSONField(default=dict, help_text="Widget configuration")
    position = models.JSONField(default=dict, help_text="Position on dashboard grid")
    is_active = models.BooleanField(default=True)
    
    # Sharing
    shared_with_teams = models.ManyToManyField(
        Team,
        related_name='shared_widgets',
        blank=True
    )
    
    class Meta:
        db_table = 'enterprise_dashboard_widgets'
        verbose_name = 'Dashboard Widget'
        verbose_name_plural = 'Dashboard Widgets'
    
    def __str__(self):
        return f"{self.name} ({self.get_widget_type_display()})"


class PerformanceMetric(models.Model, TimestampMixin):
    """
    Aggregated performance metrics for analytics
    """
    METRIC_TYPE_CHOICES = [
        ('efficiency', 'Efficiency'),
        ('productivity', 'Productivity'),
        ('quality', 'Quality'),
        ('cost', 'Cost'),
        ('time', 'Time'),
    ]
    
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='performance_metrics'
    )
    agent = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='performance_metrics',
        null=True,
        blank=True
    )
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='performance_metrics',
        null=True,
        blank=True
    )
    
    metric_type = models.CharField(max_length=20, choices=METRIC_TYPE_CHOICES)
    metric_name = models.CharField(max_length=100)
    metric_value = models.FloatField()
    unit = models.CharField(max_length=50, blank=True)
    
    # Time period
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    
    # Additional context
    metadata = models.JSONField(default=dict, blank=True)
    
    class Meta:
        db_table = 'enterprise_performance_metrics'
        verbose_name = 'Performance Metric'
        verbose_name_plural = 'Performance Metrics'
        indexes = [
            models.Index(fields=['organization', 'metric_type', 'period_start']),
            models.Index(fields=['agent', 'period_start']),
        ]
    
    def __str__(self):
        return f"{self.metric_name}: {self.metric_value} {self.unit}"
