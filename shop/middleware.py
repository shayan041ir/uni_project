import logging
from django.http import Http404
from django.shortcuts import render

logger = logging.getLogger(__name__)


class ErrorHandlingMiddleware:
    """Converts unexpected request errors into a friendly page and logs details."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            return self.get_response(request)
        except Http404:
            return render(request, 'shop/error.html', {'code': 404, 'message': 'صفحه‌ای که دنبالش هستید پیدا نشد.'}, status=404)
        except Exception:
            logger.exception('Unhandled request error: %s %s', request.method, request.path)
            return render(request, 'shop/error.html', {'code': 500, 'message': 'مشکلی پیش آمد. لطفاً دوباره تلاش کنید.'}, status=500)
