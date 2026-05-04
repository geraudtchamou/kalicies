"""
URL configuration for Kalisse Django project
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    
    # API v1 endpoints
    path('api/v1/auth/', include('kalisse.apps.users.urls')),
    path('api/v1/addresses/', include('kalisse.apps.addresses.urls')),
    path('api/v1/navigation/', include('kalisse.apps.navigation.urls')),
    path('api/v1/field-ops/', include('kalisse.apps.field_ops.urls')),
    path('api/v1/studio/', include('kalisse.apps.studio.urls')),
    path('api/v1/enterprise/', include('kalisse.apps.enterprise.urls')),
    path('api/v1/sharing/', include('kalisse.apps.sharing.urls')),
    path('api/v1/community/', include('kalisse.apps.community.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
