from django.apps import AppConfig

class AddressesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kalisse.apps.addresses'
    verbose_name = 'Addresses'
    
    def ready(self):
        # Import signals
        try:
            from . import signals
        except ImportError:
            pass
