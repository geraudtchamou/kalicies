"""Views for the Navigation app"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.gis.geos import Point
from django.db.models import Avg, Count
from django.utils import timezone
from datetime import timedelta

from kalisse.apps.navigation.models import GuidedPath, PathRecording, NavigationSession
from kalisse.apps.navigation.serializers import (
    GuidedPathSerializer,
    PathRecordingSerializer,
    NavigationSessionSerializer,
    GuidedPathCreateSerializer,
    NavigationStartSerializer,
    NavigationProgressSerializer,
)


class GuidedPathViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing guided paths
    Supports CRUD operations, publishing, and statistics
    """
    queryset = GuidedPath.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return GuidedPathCreateSerializer
        return GuidedPathSerializer
    
    def get_queryset(self):
        user = self.request.user
        queryset = GuidedPath.objects.filter(
            models.Q(creator=user) | 
            models.Q(visibility='public') |
            models.Q(organization__in=user.organizations.all())
        )
        
        # Filter by status
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)
        
        # Filter by visibility
        visibility_param = self.request.query_params.get('visibility')
        if visibility_param:
            queryset = queryset.filter(visibility=visibility_param)
        
        return queryset.select_related('creator', 'organization').prefetch_related('recordings')
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """Publish a guided path to make it available for navigation"""
        path = self.get_object()
        
        # Check permissions
        if path.creator != request.user and not request.user.has_perm('navigation.publish_path'):
            return Response(
                {'error': 'You do not have permission to publish this path'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Validate path has recordings
        if not path.recordings.exists():
            return Response(
                {'error': 'Path must have at least one recording before publishing'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        path.status = 'published'
        path.save()
        
        return Response({
            'message': 'Path published successfully',
            'path': GuidedPathSerializer(path).data
        })
    
    @action(detail=True, methods=['post'])
    def convert_from_field_track(self, request, pk=None):
        """Convert a field track into a guided path"""
        from kalisse.apps.field_ops.models import FieldTrack
        
        track_id = request.data.get('track_id')
        if not track_id:
            return Response(
                {'error': 'track_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            field_track = FieldTrack.objects.get(
                id=track_id,
                agent=request.user
            )
        except FieldTrack.DoesNotExist:
            return Response(
                {'error': 'Field track not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create guided path from field track
        track_data = field_track.track_data
        if not track_data:
            return Response(
                {'error': 'Field track has no GPS data'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Extract start and end points
        start_point = Point(track_data[0]['longitude'], track_data[0]['latitude'], srid=4326)
        end_point = Point(track_data[-1]['longitude'], track_data[-1]['latitude'], srid=4326)
        
        guided_path = GuidedPath.objects.create(
            creator=request.user,
            organization=field_track.mission.organization if field_track.mission else None,
            title=request.data.get('title', f'Path from {field_track.started_at.strftime("%Y-%m-%d")}'),
            description=request.data.get('description', ''),
            status='draft',
            start_point=start_point,
            end_point=end_point,
            total_distance=field_track.total_distance,
        )
        
        # Create recordings from track data
        recordings = []
        for idx, point in enumerate(track_data):
            recordings.append(PathRecording(
                path=guided_path,
                sequence_number=idx,
                location=Point(point['longitude'], point['latitude'], srid=4326),
                accuracy=point.get('accuracy', 10.0),
                timestamp=point.get('timestamp', field_track.started_at + timedelta(seconds=idx)),
            ))
        
        PathRecording.objects.bulk_create(recordings)
        
        return Response({
            'message': 'Guided path created from field track',
            'path': GuidedPathSerializer(guided_path).data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        """Get statistics for a guided path"""
        path = self.get_object()
        
        sessions = NavigationSession.objects.filter(path=path)
        completed_sessions = sessions.filter(status='completed')
        
        stats = {
            'total_sessions': sessions.count(),
            'completed_sessions': completed_sessions.count(),
            'success_rate': (completed_sessions.count() / sessions.count() * 100) if sessions.count() > 0 else 0,
            'average_completion_time': None,
            'deviation_count': sessions.aggregate(
                total_deviations=Count('deviation_events')
            )['total_deviations'],
        }
        
        # Calculate average completion time
        completed_with_time = completed_sessions.filter(
            started_at__isnull=False,
            completed_at__isnull=False
        )
        if completed_with_time.exists():
            avg_duration = completed_with_time.annotate(
                duration=models.F('completed_at') - models.F('started_at')
            ).aggregate(
                avg_duration=Avg('duration')
            )['avg_duration']
            if avg_duration:
                stats['average_completion_time'] = avg_duration.total_seconds()
        
        return Response(stats)


class PathRecordingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing path recordings
    Supports batch creation for efficient GPS tracking
    """
    queryset = PathRecording.objects.all()
    serializer_class = PathRecordingSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        path_id = self.request.query_params.get('path_id')
        if path_id:
            return PathRecording.objects.filter(
                path_id=path_id,
                path__creator=self.request.user
            ).order_by('sequence_number')
        return PathRecording.objects.none()
    
    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """Create multiple recordings at once"""
        path_id = request.data.get('path_id')
        recordings_data = request.data.get('recordings', [])
        
        if not path_id or not recordings_data:
            return Response(
                {'error': 'path_id and recordings are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            path = GuidedPath.objects.get(id=path_id, creator=request.user)
        except GuidedPath.DoesNotExist:
            return Response(
                {'error': 'Path not found or access denied'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create recordings
        recordings = []
        for idx, data in enumerate(recordings_data):
            recordings.append(PathRecording(
                path=path,
                sequence_number=data.get('sequence_number', idx),
                location=Point(data['longitude'], data['latitude'], srid=4326),
                accuracy=data.get('accuracy', 10.0),
                timestamp=data.get('timestamp', timezone.now()),
                instruction_text=data.get('instruction_text', ''),
                landmark_description=data.get('landmark_description', ''),
            ))
        
        PathRecording.objects.bulk_create(recordings)
        
        return Response({
            'message': f'{len(recordings)} recordings created successfully',
            'count': len(recordings)
        }, status=status.HTTP_201_CREATED)


class NavigationSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing navigation sessions
    Supports starting, updating progress, and completing navigation
    """
    queryset = NavigationSession.objects.all()
    serializer_class = NavigationSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return NavigationSession.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def start(self, request):
        """Start a new navigation session"""
        serializer = NavigationStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        path_id = serializer.validated_data['path_id']
        
        try:
            path = GuidedPath.objects.get(
                id=path_id,
                status='published'
            )
        except GuidedPath.DoesNotExist:
            return Response(
                {'error': 'Path not found or not published'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Check if user has access (for private/shared paths)
        if path.visibility == 'private' and path.creator != request.user:
            return Response(
                {'error': 'You do not have access to this path'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        session = NavigationSession.objects.create(
            user=request.user,
            path=path,
            status='active'
        )
        
        # Increment path usage count
        path.usage_count += 1
        path.save(update_fields=['usage_count'])
        
        return Response({
            'message': 'Navigation session started',
            'session': NavigationSessionSerializer(session).data,
            'path': GuidedPathSerializer(path).data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['patch'])
    def update_progress(self, request, pk=None):
        """Update navigation session progress"""
        session = self.get_object()
        
        if session.status != 'active':
            return Response(
                {'error': 'Session is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = NavigationProgressSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        current_waypoint = serializer.validated_data.get('current_waypoint')
        progress_percentage = serializer.validated_data.get('progress_percentage')
        current_location = serializer.validated_data.get('current_location')
        
        # Update session
        if current_waypoint is not None:
            session.current_waypoint = current_waypoint
        if progress_percentage is not None:
            session.progress_percentage = progress_percentage
        
        # Check for deviation
        if current_location:
            # Simplified deviation check - in production use proper geospatial logic
            path_recordings = session.path.recordings.order_by('sequence_number')
            if path_recordings.exists():
                expected_recording = path_recordings.filter(
                    sequence_number=session.current_waypoint
                ).first()
                
                if expected_recording:
                    distance = expected_recording.location.distance(current_location)
                    if distance > 50:  # 50 meters threshold
                        session.deviation_events.append({
                            'timestamp': timezone.now().isoformat(),
                            'waypoint': session.current_waypoint,
                            'distance_from_path': distance
                        })
        
        session.save()
        
        return Response({
            'message': 'Progress updated',
            'session': NavigationSessionSerializer(session).data
        })
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Mark navigation session as completed"""
        session = self.get_object()
        
        if session.status != 'active':
            return Response(
                {'error': 'Session is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.status = 'completed'
        session.completed_at = timezone.now()
        session.progress_percentage = 100.0
        session.save()
        
        # Update path success rate
        path = session.path
        sessions = NavigationSession.objects.filter(path=path)
        completed = sessions.filter(status='completed')
        path.success_rate = (completed.count() / sessions.count() * 100) if sessions.count() > 0 else 0
        path.save(update_fields=['success_rate'])
        
        return Response({
            'message': 'Navigation completed successfully',
            'session': NavigationSessionSerializer(session).data
        })
    
    @action(detail=True, methods=['post'])
    def abandon(self, request, pk=None):
        """Mark navigation session as abandoned"""
        session = self.get_object()
        
        if session.status != 'active':
            return Response(
                {'error': 'Session is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.status = 'abandoned'
        session.save()
        
        reason = request.data.get('reason', '')
        
        return Response({
            'message': 'Navigation session abandoned',
            'session': NavigationSessionSerializer(session).data,
            'reason': reason
        })
