from .models import Category, Wishlist


def store_context(request):
    count = Wishlist.objects.filter(user=request.user).count() if request.user.is_authenticated else 0
    return {'nav_categories': Category.objects.filter(is_active=True)[:6], 'wishlist_count': count}
