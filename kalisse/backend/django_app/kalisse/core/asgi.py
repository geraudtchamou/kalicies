"""
ASGI config for Kalisse Django project
Supports WebSocket connections for real-time features
"""
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kalisse.core.settings.development')

django_asgi_app = get_asgi_application()

# Import routing after Django setup
from kalisse.core.middleware.websocket import WebsocketLoggingMiddleware

urlpatterns = []  # Will be populated by app routers

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AllowedHostsOriginValidator(
        WebsocketLoggingMiddleware(
            AuthMiddlewareStack(
                URLRouter(urlpatterns)
            )
        )
    ),
})
