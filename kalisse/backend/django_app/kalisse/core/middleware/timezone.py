"""
Middleware to handle timezone support for users across Africa
"""
from django.utils import timezone
import pytz

class TimezoneMiddleware:
    """
    Sets the timezone based on user preference or default to UTC
    Supports major African timezones: WAT, CAT, EAT, GMT
    """
    
    COMMON_AFRICAN_TIMEZONES = [
        'Africa/Abidjan',      # GMT
        'Africa/Accra',        # GMT
        'Africa/Addis_Ababa',  # EAT
        'Africa/Algiers',      # CET
        'Africa/Cairo',        # EET
        'Africa/Casablanca',   # WET
        'Africa/Dakar',        # GMT
        'Africa/Dar_es_Salaam',# EAT
        'Africa/Douala',       # WAT
        'Africa/Johannesburg', # SAST
        'Africa/Kampala',      # EAT
        'Africa/Khartoum',     # CAT
        'Africa/Kigali',       # CAT
        'Africa/Lagos',        # WAT
        'Africa/Libreville',   # WAT
        'Africa/Lome',         # GMT
        'Africa/Luanda',       # WAT
        'Africa/Nairobi',      # EAT
        'Africa/Ndjamena',     # WAT
        'Africa/Niamey',       # WAT
        'Africa/Nouakchott',   # GMT
        'Africa/Ouagadougou',  # GMT
        'Africa/Porto-Novo',   # WAT
        'Africa/Tunis',        # CET
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Get timezone from user preference, header, or session
        tzname = (
            getattr(request.user, 'timezone', None) if hasattr(request, 'user') and request.user.is_authenticated else None
        ) or request.headers.get('X-Timezone') or request.session.get('timezone', 'UTC')
        
        if tzname and tzname in pytz.all_timezones:
            timezone.activate(pytz.timezone(tzname))
        else:
            timezone.deactivate()
        
        response = self.get_response(request)
        return response
