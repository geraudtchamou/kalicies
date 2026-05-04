from django.apps import AppConfig

class Field_opsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kalisse.apps.field_ops'
    verbose_name = 'Field_ops'
    
    def ready(self):
        # Import signals
        try:
            from . import signals
        except ImportError:
            pass
