from django.apps import AppConfig

class StudioConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kalisse.apps.studio'
    verbose_name = 'Studio'
    
    def ready(self):
        # Import signals
        try:
            from . import signals
        except ImportError:
            pass
