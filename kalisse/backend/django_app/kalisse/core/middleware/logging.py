"""
Logging middleware for request/response tracking
"""
import logging
import time
import json

logger = logging.getLogger(__name__)

class RequestLoggingMiddleware:
    """
    Logs incoming requests and outgoing responses for debugging and audit
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        start_time = time.time()
        
        # Log request
        log_data = {
            'method': request.method,
            'path': request.path,
            'user': str(request.user) if hasattr(request, 'user') else 'anonymous',
            'ip_address': self.get_client_ip(request),
        }
        
        logger.info(f"REQUEST: {json.dumps(log_data)}")
        
        response = self.get_response(request)
        
        # Log response
        duration = time.time() - start_time
        log_data = {
            'method': request.method,
            'path': request.path,
            'status_code': response.status_code,
            'duration_ms': round(duration * 1000, 2),
        }
        
        logger.info(f"RESPONSE: {json.dumps(log_data)}")
        
        return response
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class WebsocketLoggingMiddleware:
    """
    Logs WebSocket connections and messages
    """
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope['type'] == 'websocket':
            logger.info(f"WS CONNECT: path={scope['path']}, user={scope.get('user', 'anonymous')}")
            
            async def wrapped_send(message):
                if message['type'] == 'websocket.send':
                    logger.debug(f"WS SEND: {message.get('text', '')[:200]}")
                elif message['type'] == 'websocket.close':
                    logger.info(f"WS CLOSE: path={scope['path']}")
                await send(message)
            
            try:
                await self.app(scope, receive, wrapped_send)
            except Exception as e:
                logger.error(f"WS ERROR: {str(e)}")
                raise
        else:
            await self.app(scope, receive, send)
