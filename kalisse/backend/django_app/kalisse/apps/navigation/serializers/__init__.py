"""Serializers for the Navigation app"""
from rest_framework import serializers
from django.contrib.gis.geos import Point
from kalisse.apps.navigation.models import GuidedPath, PathRecording, NavigationSession


class PathRecordingSerializer(serializers.ModelSerializer):
    """Serializer for PathRecording model"""
    latitude = serializers.FloatField(write_only=True)
    longitude = serializers.FloatField(write_only=True)
    
    class Meta:
        model = PathRecording
        fields = [
            'id', 'sequence_number', 'location', 'latitude', 'longitude',
            'accuracy', 'timestamp', 'instruction_text', 'instruction_audio',
            'photo', 'landmark_description', 'created_at'
        ]
        read_only_fields = ['id', 'location', 'created_at']
    
    def create(self, validated_data):
        latitude = validated_data.pop('latitude')
        longitude = validated_data.pop('longitude')
        validated_data['location'] = Point(longitude, latitude, srid=4326)
        return super().create(validated_data)


class GuidedPathSerializer(serializers.ModelSerializer):
    """Serializer for GuidedPath model with related data"""
    creator_name = serializers.CharField(source='creator.username', read_only=True)
    organization_name = serializers.CharField(source='organization.name', read_only=True)
    recordings_count = serializers.SerializerMethodField()
    
    class Meta:
        model = GuidedPath
        fields = [
            'id', 'title', 'description', 'status', 'visibility',
            'creator', 'creator_name', 'organization', 'organization_name',
            'start_point', 'end_point', 'total_distance', 'estimated_duration',
            'waypoints', 'voice_instructions', 'visual_landmarks',
            'usage_count', 'success_rate', 'recordings_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'usage_count', 'success_rate']
    
    def get_recordings_count(self, obj):
        return obj.recordings.count()


class GuidedPathCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a new GuidedPath"""
    start_latitude = serializers.FloatField(write_only=True)
    start_longitude = serializers.FloatField(write_only=True)
    end_latitude = serializers.FloatField(write_only=True)
    end_longitude = serializers.FloatField(write_only=True)
    
    class Meta:
        model = GuidedPath
        fields = [
            'title', 'description', 'status', 'visibility',
            'start_latitude', 'start_longitude',
            'end_latitude', 'end_longitude',
            'total_distance', 'estimated_duration',
            'waypoints', 'voice_instructions', 'visual_landmarks'
        ]
    
    def create(self, validated_data):
        start_latitude = validated_data.pop('start_latitude')
        start_longitude = validated_data.pop('start_longitude')
        end_latitude = validated_data.pop('end_latitude')
        end_longitude = validated_data.pop('end_longitude')
        
        validated_data['start_point'] = Point(start_longitude, start_latitude, srid=4326)
        validated_data['end_point'] = Point(end_longitude, end_latitude, srid=4326)
        validated_data['creator'] = self.context['request'].user
        
        # Set organization if user belongs to one
        user = self.context['request'].user
        if hasattr(user, 'organizations') and user.organizations.exists():
            validated_data['organization'] = user.organizations.first()
        
        return super().create(validated_data)


class NavigationSessionSerializer(serializers.ModelSerializer):
    """Serializer for NavigationSession model"""
    user_name = serializers.CharField(source='user.username', read_only=True)
    path_title = serializers.CharField(source='path.title', read_only=True)
    path = GuidedPathSerializer(read_only=True)
    
    class Meta:
        model = NavigationSession
        fields = [
            'id', 'user', 'user_name', 'path', 'path_title',
            'status', 'started_at', 'completed_at',
            'current_waypoint', 'progress_percentage',
            'deviation_events', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class NavigationStartSerializer(serializers.Serializer):
    """Serializer for starting a navigation session"""
    path_id = serializers.IntegerField()


class NavigationProgressSerializer(serializers.Serializer):
    """Serializer for updating navigation progress"""
    current_waypoint = serializers.IntegerField(required=False, min_value=0)
    progress_percentage = serializers.FloatField(required=False, min_value=0.0, max_value=100.0)
    current_latitude = serializers.FloatField(required=False)
    current_longitude = serializers.FloatField(required=False)
    
    def get_current_location(self):
        """Helper to get current location as Point"""
        data = self.validated_data
        if 'current_latitude' in data and 'current_longitude' in data:
            return Point(data['current_longitude'], data['current_latitude'], srid=4326)
        return None
    
    @property
    def validated_data(self):
        data = super().validated_data
        # Add current_location property
        if 'current_latitude' in data and 'current_longitude' in data:
            data['current_location'] = Point(
                data['current_longitude'],
                data['current_latitude'],
                srid=4326
            )
        return data
