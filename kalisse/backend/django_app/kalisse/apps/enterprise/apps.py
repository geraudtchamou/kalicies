from django.apps import AppConfig

class EnterpriseConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kalisse.apps.enterprise'
    verbose_name = 'Enterprise'
    
    def ready(self):
        # Import signals
        try:
            from . import signals
        except ImportError:
            pass
