"""
Community models for Kalisse application
Supports gamification, collaborative validation, and community reporting
"""
from django.db import models
from django.contrib.gis.db import models as gismodels
from django.conf import settings
import uuid


class UserBadge(models.Model):
    """
    Badges that users can earn through community contributions
    """
    BADGE_TYPE_CHOICES = [
        ('explorer', 'Neighborhood Explorer'),
        ('guide', 'Certified Guide'),
        ('validator', 'Super Validator'),
        ('contributor', 'Top Contributor'),
        ('pioneer', 'Area Pioneer'),
        ('helper', 'Community Helper'),
    ]
    
    name = models.CharField(max_length=100)
    badge_type = models.CharField(max_length=30, choices=BADGE_TYPE_CHOICES, unique=True)
    description = models.TextField()
    icon = models.CharField(max_length=100, help_text="Icon class or emoji")
    points_required = models.IntegerField(default=0)
    criteria_description = models.TextField(help_text="What the user needs to do to earn this badge")
    
    class Meta:
        db_table = 'community_user_badges'
        verbose_name = 'User Badge'
        verbose_name_plural = 'User Badges'
    
    def __str__(self):
        return self.name


class UserProfile(models.Model):
    """
    Extended user profile with gamification features
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='community_profile'
    )
    
    # Gamification stats
    total_points = models.IntegerField(default=0)
    available_points = models.IntegerField(default=0)  # Points not yet spent
    level = models.IntegerField(default=1)
    
    # Badges
    badges = models.ManyToManyField(
        UserBadge,
        through='UserBadgeAward',
        related_name='users'
    )
    
    # Rankings
    neighborhood_rank = models.IntegerField(default=0)
    city_rank = models.IntegerField(default=0)
    country_rank = models.IntegerField(default=0)
    
    # Activity stats
    addresses_validated = models.IntegerField(default=0)
    paths_contributed = models.IntegerField(default=0)
    reports_submitted = models.IntegerField(default=0)
    reports_verified = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'community_user_profiles'
        verbose_name = 'Community User Profile'
        verbose_name_plural = 'Community User Profiles'
    
    def __str__(self):
        return f"{self.user.username} - Level {self.level} ({self.total_points} pts)"
    
    def add_points(self, points, reason=''):
        """Add points to user profile"""
        self.total_points += points
        self.available_points += points
        self.save(update_fields=['total_points', 'available_points'])
        
        # Create points transaction
        PointsTransaction.objects.create(
            user=self.user,
            points=points,
            transaction_type='earn',
            reason=reason
        )
        
        # Check for level up
        self.check_level_up()
    
    def spend_points(self, points, reason=''):
        """Spend points from user profile"""
        if self.available_points < points:
            raise ValueError("Insufficient points")
        
        self.available_points -= points
        self.save(update_fields=['available_points'])
        
        PointsTransaction.objects.create(
            user=self.user,
            points=-points,
            transaction_type='spend',
            reason=reason
        )
    
    def check_level_up(self):
        """Check and update user level based on points"""
        # Simple leveling: every 100 points = 1 level
        new_level = (self.total_points // 100) + 1
        if new_level > self.level:
            self.level = new_level
            self.save(update_fields=['level'])


class UserBadgeAward(models.Model):
    """
    Tracks when users earn badges
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    badge = models.ForeignKey(UserBadge, on_delete=models.CASCADE)
    awarded_at = models.DateTimeField(auto_now_add=True)
    awarded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='badges_awarded'
    )
    reason = models.TextField(blank=True)
    
    class Meta:
        db_table = 'community_user_badge_awards'
        verbose_name = 'User Badge Award'
        verbose_name_plural = 'User Badge Awards'
        unique_together = ['user', 'badge']
    
    def __str__(self):
        return f"{self.user.username} - {self.badge.name}"


class PointsTransaction(models.Model):
    """
    Tracks all point transactions for users
    """
    TRANSACTION_TYPE_CHOICES = [
        ('earn', 'Earned'),
        ('spend', 'Spent'),
        ('expire', 'Expired'),
        ('adjustment', 'Manual Adjustment'),
    ]
    
    REASON_CHOICES = [
        ('address_validation', 'Address Validation'),
        ('path_contribution', 'Path Contribution'),
        ('report_submission', 'Report Submission'),
        ('report_verification', 'Report Verification'),
        ('poi_addition', 'POI Addition'),
        ('referral', 'User Referral'),
        ('daily_bonus', 'Daily Bonus'),
        ('reward_redemption', 'Reward Redemption'),
        ('manual', 'Manual Adjustment'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='points_transactions'
    )
    points = models.IntegerField()
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES)
    reason = models.CharField(max_length=30, choices=REASON_CHOICES)
    reason_detail = models.TextField(blank=True)
    
    balance_after = models.IntegerField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'community_points_transactions'
        verbose_name = 'Points Transaction'
        verbose_name_plural = 'Points Transactions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['transaction_type']),
        ]
    
    def __str__(self):
        sign = '+' if self.points > 0 else ''
        return f"{self.user.username}: {sign}{self.points} pts ({self.get_reason_display()})"


class AddressValidation(models.Model):
    """
    Community-driven address validation system
    """
    STATUS_CHOICES = [
        ('pending', 'Pending Validation'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('flagged', 'Flagged for Review'),
    ]
    
    address = models.ForeignKey(
        'addresses.DigitalAddress',
        on_delete=models.CASCADE,
        related_name='validations'
    )
    validator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='validations_performed'
    )
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    confidence_score = models.FloatField(
        default=0.0,
        help_text="Confidence score based on number of validations"
    )
    
    validation_notes = models.TextField(blank=True)
    photos = models.JSONField(default=list, blank=True, help_text="URLs of validation photos")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'community_address_validations'
        verbose_name = 'Address Validation'
        verbose_name_plural = 'Address Validations'
        unique_together = ['address', 'validator']
        indexes = [
            models.Index(fields=['address', 'status']),
            models.Index(fields=['validator', 'created_at']),
        ]
    
    def __str__(self):
        return f"Validation of {self.address} by {self.validator.username}"
    
    def calculate_confidence(self):
        """Calculate confidence score based on validations"""
        total_validations = AddressValidation.objects.filter(
            address=self.address,
            status='verified'
        ).count()
        rejections = AddressValidation.objects.filter(
            address=self.address,
            status='rejected'
        ).count()
        
        if total_validations + rejections == 0:
            self.confidence_score = 0.0
        else:
            self.confidence_score = min(1.0, total_validations / 3.0)  # Cap at 1.0 after 3 validations
        
        self.save(update_fields=['confidence_score'])


class CommunityReport(models.Model):
    """
    Waze-like community reporting for real-time issues
    """
    REPORT_TYPE_CHOICES = [
        ('road_closed', 'Road Closed'),
        ('flood', 'Flooded Area'),
        ('construction', 'Construction Work'),
        ('accident', 'Accident'),
        ('hazard', 'Road Hazard'),
        ('insecurity', 'Security Issue'),
        ('market', 'Temporary Market'),
        ('event', 'Special Event'),
        ('other', 'Other'),
    ]
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports_submitted'
    )
    
    report_type = models.CharField(max_length=30, choices=REPORT_TYPE_CHOICES)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='medium')
    
    location = gismodels.PointField(geography=True)
    location_accuracy = models.FloatField(null=True, blank=True)
    
    description = models.TextField()
    photos = models.JSONField(default=list, blank=True)
    
    # Status tracking
    status = models.CharField(
        max_length=20,
        choices=[
            ('active', 'Active'),
            ('verified', 'Verified by Community'),
            ('resolved', 'Resolved'),
            ('expired', 'Expired'),
            ('false', 'False Report'),
        ],
        default='active'
    )
    
    verified_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='reports_verified',
        blank=True
    )
    verification_count = models.IntegerField(default=0)
    
    expires_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports_resolved'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'community_reports'
        verbose_name = 'Community Report'
        verbose_name_plural = 'Community Reports'
        indexes = [
            models.Index(fields=['location']),
            models.Index(fields=['report_type', 'status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_report_type_display()} - {self.get_severity_display()}"
    
    def verify(self, user):
        """Add a verification to this report"""
        if user not in self.verified_by.all():
            self.verified_by.add(user)
            self.verification_count += 1
            
            # Auto-verify after 3 verifications
            if self.verification_count >= 3 and self.status == 'active':
                self.status = 'verified'
            
            self.save(update_fields=['verification_count', 'status'])
            
            # Reward the verifier
            profile = user.community_profile
            profile.add_points(10, reason='report_verification')


class POIContribution(models.Model):
    """
    User-contributed Points of Interest
    """
    CATEGORY_CHOICES = [
        ('shop', 'Shop'),
        ('restaurant', 'Restaurant'),
        ('school', 'School'),
        ('hospital', 'Hospital'),
        ('pharmacy', 'Pharmacy'),
        ('bank', 'Bank/ATM'),
        ('transport', 'Transport'),
        ('landmark', 'Landmark'),
        ('government', 'Government'),
        ('other', 'Other'),
    ]
    
    contributor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='poi_contributions'
    )
    
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    subcategory = models.CharField(max_length=100, blank=True)
    
    location = gismodels.PointField(geography=True)
    address = models.ForeignKey(
        'addresses.DigitalAddress',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pois'
    )
    
    description = models.TextField(blank=True)
    photos = models.JSONField(default=list, blank=True)
    contact_info = models.JSONField(default=dict, blank=True)
    
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending Review'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        default='pending'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'community_poi_contributions'
        verbose_name = 'POI Contribution'
        verbose_name_plural = 'POI Contributions'
        indexes = [
            models.Index(fields=['location']),
            models.Index(fields=['category', 'status']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"
