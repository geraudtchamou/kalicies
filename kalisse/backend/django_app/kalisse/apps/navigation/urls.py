"""URL patterns for the Navigation app"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from kalisse.apps.navigation.views import (
    GuidedPathViewSet,
    PathRecordingViewSet,
    NavigationSessionViewSet,
)

app_name = 'navigation'

router = DefaultRouter()
router.register(r'paths', GuidedPathViewSet, basename='guided-path')
router.register(r'recordings', PathRecordingViewSet, basename='path-recording')
router.register(r'sessions', NavigationSessionViewSet, basename='navigation-session')

urlpatterns = [
    path('', include(router.urls)),
]
