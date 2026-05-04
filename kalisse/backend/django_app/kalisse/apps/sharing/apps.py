from django.apps import AppConfig

class SharingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kalisse.apps.sharing'
    verbose_name = 'Sharing'
    
    def ready(self):
        # Import signals
        try:
            from . import signals
        except ImportError:
            pass
