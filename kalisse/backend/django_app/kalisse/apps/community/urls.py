"""
Community app URL routing
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from kalisse.apps.community.views import (
    UserBadgeViewSet, UserProfileViewSet, AddressValidationViewSet,
    CommunityReportViewSet, POIContributionViewSet
)

router = DefaultRouter()
router.register(r'badges', UserBadgeViewSet, basename='badge')
router.register(r'profiles', UserProfileViewSet, basename='profile')
router.register(r'validations', AddressValidationViewSet, basename='validation')
router.register(r'reports', CommunityReportViewSet, basename='report')
router.register(r'pois', POIContributionViewSet, basename='poi')

urlpatterns = [
    path('', include(router.urls)),
]
