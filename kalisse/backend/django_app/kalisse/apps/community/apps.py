"""
Community & Gamification Module for Kalisse
Enables crowdsourcing, validation, rewards, and community reporting
"""
from django.apps import AppConfig


class CommunityConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kalisse.apps.community'
    verbose_name = 'Community & Gamification'
    
    def ready(self):
        # Import signals when app is ready
        try:
            from . import signals
        except ImportError:
            pass
