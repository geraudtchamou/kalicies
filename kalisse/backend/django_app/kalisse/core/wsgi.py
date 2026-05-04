"""
WSGI config for Kalisse Django project
"""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kalisse.core.settings.development')

application = get_wsgi_application()
