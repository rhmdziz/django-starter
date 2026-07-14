import threading

_thread_locals = threading.local()

def get_current_request():
    return getattr(_thread_locals, 'request', None)

def get_current_user():
    request = get_current_request()
    if request and hasattr(request, 'user'):
        return request.user
    return None

class ThreadLocalMiddleware:
    """
    Middleware that stores the request object in thread local storage.
    This allows us to access the request and user outside of a view context (e.g. in signals).
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _thread_locals.request = request
        
        response = self.get_response(request)
        
        if hasattr(_thread_locals, 'request'):
            del _thread_locals.request
            
        return response
