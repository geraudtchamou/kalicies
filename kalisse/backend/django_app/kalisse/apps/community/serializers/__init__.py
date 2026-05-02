"""
Community serializers for API endpoints
"""
from rest_framework import serializers
from kalisse.apps.community.models import (
    UserBadge, UserProfile, UserBadgeAward, PointsTransaction,
    AddressValidation, CommunityReport, POIContribution
)


class UserBadgeSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserBadge
        fields = ['id', 'name', 'badge_type', 'description', 'icon', 
                  'points_required', 'criteria_description']


class UserBadgeAwardSerializer(serializers.ModelSerializer):
    badge = UserBadgeSerializer(read_only=True)
    awarded_by_username = serializers.CharField(source='awarded_by.username', read_only=True)
    
    class Meta:
        model = UserBadgeAward
        fields = ['id', 'badge', 'awarded_at', 'awarded_by_username', 'reason']


class PointsTransactionSerializer(serializers.ModelSerializer):
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)
    
    class Meta:
        model = PointsTransaction
        fields = ['id', 'points', 'transaction_type', 'transaction_type_display',
                  'reason', 'reason_display', 'reason_detail', 'balance_after', 'created_at']


class UserProfileSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    badges = UserBadgeAwardSerializer(many=True, read_only=True, source='userbadgeaward_set')
    recent_transactions = PointsTransactionSerializer(
        many=True, read_only=True, 
        source='points_transactions_set'
    )
    
    class Meta:
        model = UserProfile
        fields = ['id', 'user_username', 'total_points', 'available_points', 'level',
                  'neighborhood_rank', 'city_rank', 'country_rank',
                  'addresses_validated', 'paths_contributed', 
                  'reports_submitted', 'reports_verified',
                  'badges', 'recent_transactions', 'created_at', 'updated_at']


class AddressValidationSerializer(serializers.ModelSerializer):
    validator_username = serializers.CharField(source='validator.username', read_only=True)
    address_id = serializers.IntegerField(source='address.id', read_only=True)
    
    class Meta:
        model = AddressValidation
        fields = ['id', 'address_id', 'validator_username', 'status', 
                  'confidence_score', 'validation_notes', 'photos',
                  'created_at', 'updated_at']
        read_only_fields = ['validator', 'confidence_score']


class CommunityReportSerializer(serializers.ModelSerializer):
    reporter_username = serializers.CharField(source='reporter.username', read_only=True)
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    verification_count = serializers.IntegerField(read_only=True)
    location = serializers.SerializerMethodField()
    
    class Meta:
        model = CommunityReport
        fields = ['id', 'reporter_username', 'report_type', 'report_type_display',
                  'severity', 'severity_display', 'location', 'location_accuracy',
                  'description', 'photos', 'status', 'verification_count',
                  'expires_at', 'resolved_at', 'created_at', 'updated_at']
        read_only_fields = ['reporter', 'verified_by', 'verification_count']
    
    def get_location(self, obj):
        if obj.location:
            return {
                'type': 'Point',
                'coordinates': [obj.location.x, obj.location.y]
            }
        return None


class POIContributionSerializer(serializers.ModelSerializer):
    contributor_username = serializers.CharField(source='contributor.username', read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    location = serializers.SerializerMethodField()
    
    class Meta:
        model = POIContribution
        fields = ['id', 'contributor_username', 'name', 'category', 'category_display',
                  'subcategory', 'location', 'address', 'description', 'photos',
                  'contact_info', 'status', 'created_at', 'updated_at']
        read_only_fields = ['contributor', 'status']
    
    def get_location(self, obj):
        if obj.location:
            return {
                'type': 'Point',
                'coordinates': [obj.location.x, obj.location.y]
            }
        return None
