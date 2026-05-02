"""
Community views for API endpoints
"""
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.gis.geos import Point
from django.db.models import Count, Q
from kalisse.apps.community.models import (
    UserBadge, UserProfile, UserBadgeAward, PointsTransaction,
    AddressValidation, CommunityReport, POIContribution
)
from kalisse.apps.community.serializers import (
    UserBadgeSerializer, UserProfileSerializer, UserBadgeAwardSerializer,
    PointsTransactionSerializer, AddressValidationSerializer,
    CommunityReportSerializer, POIContributionSerializer
)


class UserBadgeViewSet(viewsets.ReadOnlyModelViewSet):
    """View badges available to earn"""
    queryset = UserBadge.objects.all()
    serializer_class = UserBadgeSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


class UserProfileViewSet(viewsets.ModelViewSet):
    """Manage user community profiles"""
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return UserProfile.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def leaderboard(self, request):
        """Get leaderboard by points"""
        scope = request.query_params.get('scope', 'city')  # neighborhood, city, country
        limit = int(request.query_params.get('limit', 50))
        
        profiles = UserProfile.objects.select_related('user').order_by('-total_points')[:limit]
        serializer = UserProfileSerializer(profiles, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def spend_points(self, request):
        """Spend points on rewards"""
        profile = request.user.community_profile
        points = request.data.get('points', 0)
        reason = request.data.get('reason', 'reward_redemption')
        
        try:
            profile.spend_points(points, reason)
            return Response({'status': 'success', 'available_points': profile.available_points})
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class AddressValidationViewSet(viewsets.ModelViewSet):
    """Validate addresses collaboratively"""
    serializer_class = AddressValidationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        # Show pending validations or user's own validations
        return AddressValidation.objects.filter(
            Q(validator=user) | Q(status='pending')
        ).select_related('address', 'validator')
    
    def perform_create(self, serializer):
        serializer.save(validator=self.request.user)
    
    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        """Mark validation as verified"""
        validation = self.get_object()
        validation.status = 'verified'
        validation.save()
        validation.calculate_confidence()
        return Response({'status': 'verified', 'confidence_score': validation.confidence_score})
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Mark validation as rejected"""
        validation = self.get_object()
        validation.status = 'rejected'
        validation.save()
        validation.calculate_confidence()
        return Response({'status': 'rejected', 'confidence_score': validation.confidence_score})


class CommunityReportViewSet(viewsets.ModelViewSet):
    """Submit and manage community reports"""
    serializer_class = CommunityReportSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        # Only show active/verified reports in the area
        queryset = CommunityReport.objects.filter(
            status__in=['active', 'verified']
        ).select_related('reporter')
        
        # Filter by location if provided
        lat = self.request.query_params.get('lat')
        lon = self.request.query_params.get('lon')
        radius = float(self.request.query_params.get('radius', 5000))  # 5km default
        
        if lat and lon:
            from django.contrib.gis.db.models.functions import Distance
            from django.contrib.gis.geos import Point
            user_location = Point(float(lon), float(lat))
            queryset = queryset.annotate(
                distance=Distance('location', user_location)
            ).filter(distance__lte=radius).order_by('distance')
        
        return queryset
    
    def perform_create(self, serializer):
        # Extract location from request data
        location_data = self.request.data.get('location')
        if location_data and location_data.get('type') == 'Point':
            coords = location_data['coordinates']
            location = Point(coords[0], coords[1])
            serializer.save(reporter=self.request.user, location=location)
        else:
            serializer.save(reporter=self.request.user)
    
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirm a report (add verification)"""
        report = self.get_object()
        report.verify(request.user)
        serializer = self.get_serializer(report)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Mark report as resolved"""
        report = self.get_object()
        report.status = 'resolved'
        report.resolved_by = request.user
        report.resolved_at = timezone.now()
        report.save()
        return Response({'status': 'resolved'})


class POIContributionViewSet(viewsets.ModelViewSet):
    """Contribute and manage POIs"""
    serializer_class = POIContributionSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        queryset = POIContribution.objects.filter(status='approved')
        
        # Filter by category
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        
        # Filter by location
        lat = self.request.query_params.get('lat')
        lon = self.request.query_params.get('lon')
        radius = float(self.request.query_params.get('radius', 2000))
        
        if lat and lon:
            from django.contrib.gis.db.models.functions import Distance
            from django.contrib.gis.geos import Point
            user_location = Point(float(lon), float(lat))
            queryset = queryset.annotate(
                distance=Distance('location', user_location)
            ).filter(distance__lte=radius).order_by('distance')
        
        return queryset
    
    def perform_create(self, serializer):
        location_data = self.request.data.get('location')
        if location_data and location_data.get('type') == 'Point':
            coords = location_data['coordinates']
            location = Point(coords[0], coords[1])
            serializer.save(contributor=self.request.user, location=location)
        else:
            serializer.save(contributor=self.request.user)
