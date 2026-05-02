from django.apps import AppConfig

class NavigationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kalisse.apps.navigation'
    verbose_name = 'Navigation'
    
    def ready(self):
        # Import signals
        try:
            from . import signals
        except ImportError:
            pass
