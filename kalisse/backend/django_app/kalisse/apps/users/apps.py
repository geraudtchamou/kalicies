from django.apps import AppConfig

class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kalisse.apps.users'
    verbose_name = 'Users'
    
    def ready(self):
        # Import signals
        try:
            from . import signals
        except ImportError:
            pass
