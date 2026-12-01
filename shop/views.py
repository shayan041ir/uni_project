import logging
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.conf import settings
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .forms import CheckoutForm, ProfileForm, RegisterForm
from .models import BlogPost, Category, ContactMessage, CustomerProfile, Order, OrderItem, Product, Ticket, TicketMessage, Wishlist
from .payment_gateway import GatewayError, ZarinpalGateway

logger = logging.getLogger(__name__)


def safe_next_url(request, fallback):
    candidate = request.POST.get('next', '')
    if candidate and url_has_allowed_host_and_scheme(candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return candidate
    return reverse(fallback)


def cart_data(request):
    cart = request.session.get('cart', {})
    products = Product.objects.filter(id__in=cart.keys(), is_active=True).select_related('category')
    lines, total, count = [], 0, 0
    for product in products:
        quantity = min(max(int(cart.get(str(product.id), 0)), 0), 99)
        if quantity:
            subtotal = product.price * quantity
            lines.append({'product': product, 'quantity': quantity, 'subtotal': subtotal})
            total += subtotal
            count += quantity
    return lines, total, count


def home(request):
    return render(request, 'shop/home.html', {
        'featured': Product.objects.filter(is_active=True, is_featured=True).select_related('category')[:4],
        'new_products': Product.objects.filter(is_active=True).select_related('category')[:8],
        'posts': BlogPost.objects.filter(is_published=True)[:3],
        'categories': Category.objects.filter(is_active=True)[:4],
    })


def about(request):
    return render(request, 'shop/about.html')


def contact(request):
    if request.method == 'POST':
        name, contact_info, body = (request.POST.get(k, '').strip() for k in ('name', 'contact', 'message'))
        if not name or not contact_info or not body:
            messages.error(request, 'لطفاً همه بخش‌ها را کامل کنید.')
        else:
            ContactMessage.objects.create(name=name[:120], contact=contact_info[:180], body=body)
            messages.success(request, 'پیام شما ثبت شد؛ کارشناسان ما به‌زودی با شما تماس می‌گیرند.')
            return redirect('contact')
    return render(request, 'shop/contact.html')


def product_list(request):
    qs = Product.objects.filter(is_active=True).select_related('category')
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    if query:
        qs = qs.filter(Q(name__icontains=query) | Q(description__icontains=query) | Q(sku__icontains=query))
    if category:
        qs = qs.filter(category__slug=category)
    page = Paginator(qs, 12).get_page(request.GET.get('page'))
    return render(request, 'shop/products.html', {'page': page, 'categories': Category.objects.filter(is_active=True), 'selected_category': category, 'query': query})


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    return render(request, 'shop/product_detail.html', {'product': product, 'related': Product.objects.filter(category=product.category, is_active=True).exclude(pk=product.pk)[:4]})


def blog_list(request):
    page = Paginator(BlogPost.objects.filter(is_published=True), 9).get_page(request.GET.get('page'))
    return render(request, 'shop/blog.html', {'page': page})


def blog_detail(request, slug):
    post = get_object_or_404(BlogPost, slug=slug, is_published=True)
    return render(request, 'shop/blog_detail.html', {'post': post})


def cart_view(request):
    lines, total, count = cart_data(request)
    return render(request, 'shop/cart.html', {'lines': lines, 'total': total, 'cart_count': count})


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    cart = request.session.get('cart', {})
    try:
        quantity = max(1, min(int(request.POST.get('quantity', 1)), 99))
    except (TypeError, ValueError):
        return HttpResponseBadRequest('تعداد نامعتبر است.')
    current = int(cart.get(str(product.id), 0))
    if current + quantity > product.stock:
        messages.error(request, 'تعداد انتخاب‌شده بیشتر از موجودی محصول است.')
    else:
        cart[str(product.id)] = current + quantity
        request.session['cart'] = cart
        messages.success(request, 'محصول به سبد خرید اضافه شد.')
    return redirect(safe_next_url(request, 'cart'))


@require_POST
def cart_update(request, product_id):
    cart = request.session.get('cart', {})
    try:
        quantity = int(request.POST.get('quantity', 0))
    except (TypeError, ValueError):
        return HttpResponseBadRequest('تعداد نامعتبر است.')
    product = get_object_or_404(Product, pk=product_id)
    if quantity <= 0:
        cart.pop(str(product_id), None)
    elif quantity <= product.stock:
        cart[str(product_id)] = min(quantity, 99)
    else:
        messages.error(request, 'موجودی کافی نیست.')
    request.session['cart'] = cart
    return redirect('cart')


@login_required
def checkout(request):
    lines, total, _ = cart_data(request)
    if not lines:
        messages.info(request, 'سبد خرید شما خالی است.')
        return redirect('products')
    profile = getattr(request.user, 'customer_profile', None)
    initial = {'full_name': request.user.get_full_name(), 'phone': profile.phone if profile else '', 'address': profile.address if profile else '', 'postal_code': profile.postal_code if profile else ''}
    form = CheckoutForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                order = Order.objects.create(user=request.user, total=total, **form.cleaned_data)
                OrderItem.objects.bulk_create([OrderItem(order=order, product=line['product'], quantity=line['quantity'], unit_price=line['product'].price) for line in lines])
            return redirect('payment', order_id=order.pk)
        except Exception:
            logger.exception('Could not create order for user %s', request.user.pk)
            messages.error(request, 'ثبت سفارش با خطا مواجه شد. لطفاً دوباره تلاش کنید.')
    return render(request, 'shop/checkout.html', {'form': form, 'lines': lines, 'total': total})


@login_required
def payment(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    if order.payment_status == Order.PaymentStatus.PAID:
        return redirect('order_detail', tracking_code=order.tracking_code)
    if request.method == 'POST':
        if settings.PAYMENT_GATEWAY == 'zarinpal':
            try:
                if order.payment_authority and order.payment_authority_created_at and timezone.now() - order.payment_authority_created_at < timedelta(minutes=20):
                    return redirect(f'https://payment.zarinpal.com/pg/StartPay/{order.payment_authority}')
                callback = request.build_absolute_uri(reverse('payment_callback', args=[order.pk]))
                authority, payment_url = ZarinpalGateway.start(order, callback)
                order.payment_authority = authority
                order.payment_authority_created_at = timezone.now()
                order.save(update_fields=['payment_authority', 'payment_authority_created_at'])
                return redirect(payment_url)
            except GatewayError as exc:
                messages.error(request, str(exc))
                return render(request, 'shop/payment.html', {'order': order, 'demo_payment': False})
        try:
            with transaction.atomic():
                order = Order.objects.select_for_update().get(pk=order.pk)
                if order.payment_status == Order.PaymentStatus.PAID:
                    return redirect('order_detail', tracking_code=order.tracking_code)
                for item in order.items.select_related('product'):
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    if product.stock < item.quantity or not product.is_active:
                        raise ValueError('موجودی محصول تغییر کرده است.')
                for item in order.items.select_related('product'):
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    product.stock -= item.quantity
                    product.save(update_fields=['stock'])
                order.payment_status = Order.PaymentStatus.PAID
                order.status = Order.Status.PAID
                order.save(update_fields=['payment_status', 'status', 'updated_at'])
                request.session['cart'] = {}
            messages.success(request, 'پرداخت آزمایشی با موفقیت انجام شد.')
            return redirect('order_detail', tracking_code=order.tracking_code)
        except ValueError as exc:
            order.payment_status = Order.PaymentStatus.FAILED
            order.save(update_fields=['payment_status'])
            messages.error(request, str(exc))
            return redirect('cart')
        except Exception:
            logger.exception('Payment simulation failed for order %s', order.pk)
            messages.error(request, 'پرداخت انجام نشد. دوباره تلاش کنید.')
    return render(request, 'shop/payment.html', {'order': order, 'demo_payment': True})


def payment_callback(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    if request.GET.get('Authority', '') != order.payment_authority:
        logger.warning('Payment callback authority mismatch for order %s', order.pk)
        return redirect('home')
    if request.GET.get('Status') != 'OK':
        order.payment_status = Order.PaymentStatus.FAILED
        order.payment_authority = ''
        order.payment_authority_created_at = None
        order.save(update_fields=['payment_status', 'payment_authority', 'payment_authority_created_at'])
        messages.error(request, 'پرداخت توسط شما لغو شد یا ناموفق بود.')
        return redirect('order_detail', tracking_code=order.tracking_code) if request.user == order.user else redirect('home')
    try:
        authority = request.GET.get('Authority', '')
        verified, ref_id = ZarinpalGateway.verify(order, authority)
        if not verified:
            order.payment_status = Order.PaymentStatus.FAILED
            order.payment_authority = ''
            order.payment_authority_created_at = None
            order.save(update_fields=['payment_status', 'payment_authority', 'payment_authority_created_at'])
            messages.error(request, 'تأیید پرداخت از درگاه انجام نشد.')
            return redirect('order_detail', tracking_code=order.tracking_code) if request.user == order.user else redirect('home')
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk)
            if order.payment_status != Order.PaymentStatus.PAID:
                for item in order.items.select_related('product'):
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    if product.stock < item.quantity or not product.is_active:
                        raise ValueError('موجودی کافی نیست؛ با پشتیبانی تماس بگیرید.')
                for item in order.items.select_related('product'):
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    product.stock -= item.quantity
                    product.save(update_fields=['stock'])
                order.payment_status = Order.PaymentStatus.PAID
                order.status = Order.Status.PAID
                order.payment_ref_id = ref_id
                order.save(update_fields=['payment_status', 'status', 'payment_ref_id', 'updated_at'])
        if request.user.is_authenticated and request.user.pk == order.user_id:
            request.session['cart'] = {}
        messages.success(request, f'پرداخت با موفقیت تأیید شد. شماره مرجع: {ref_id}')
        return redirect('order_detail', tracking_code=order.tracking_code) if request.user == order.user else redirect('home')
    except (GatewayError, ValueError):
        logger.exception('Gateway verification failed for order %s', order.pk)
        messages.error(request, 'تأیید پرداخت یا موجودی سفارش با مشکل روبه‌رو شد. با پشتیبانی تماس بگیرید.')
        return redirect('order_detail', tracking_code=order.tracking_code) if request.user == order.user else redirect('home')


@login_required
def account(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    form = ProfileForm(request.POST or None, initial={
        'first_name': request.user.first_name, 'last_name': request.user.last_name,
        'email': request.user.email, 'phone': profile.phone, 'address': profile.address,
        'postal_code': profile.postal_code,
    })
    if request.method == 'POST' and form.is_valid():
        request.user.first_name = form.cleaned_data['first_name']
        request.user.last_name = form.cleaned_data['last_name']
        request.user.email = form.cleaned_data['email']
        request.user.save(update_fields=['first_name', 'last_name', 'email'])
        profile.phone = form.cleaned_data['phone']
        profile.address = form.cleaned_data['address']
        profile.postal_code = form.cleaned_data['postal_code']
        profile.save()
        messages.success(request, 'اطلاعات حساب شما ذخیره شد.')
        return redirect('account')
    orders = request.user.orders.prefetch_related('items')[:5]
    return render(request, 'shop/account.html', {'orders': orders, 'tickets': request.user.tickets.all()[:5], 'favorites': request.user.wishlist_items.count(), 'profile_form': form})


@login_required
def order_list(request):
    return render(request, 'shop/orders.html', {'orders': request.user.orders.prefetch_related('items')})


@login_required
def order_detail(request, tracking_code):
    order = get_object_or_404(Order.objects.prefetch_related('items__product'), tracking_code=tracking_code, user=request.user)
    return render(request, 'shop/order_detail.html', {'order': order})


@login_required
def wishlist(request):
    return render(request, 'shop/wishlist.html', {'items': request.user.wishlist_items.select_related('product__category')})


@login_required
@require_POST
def wishlist_toggle(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.delete()
    messages.success(request, 'به علاقه‌مندی‌ها اضافه شد.' if created else 'از علاقه‌مندی‌ها حذف شد.')
    return redirect(safe_next_url(request, 'wishlist'))


def register(request):
    if request.user.is_authenticated:
        return redirect('account')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'حساب کاربری شما ساخته شد.')
        return redirect('account')
    return render(request, 'shop/register.html', {'form': form})


@login_required
def ticket_list(request):
    if request.method == 'POST':
        subject = request.POST.get('subject', '').strip()
        body = request.POST.get('body', '').strip()
        if not subject or not body:
            messages.error(request, 'موضوع و متن پیام را وارد کنید.')
        else:
            ticket = Ticket.objects.create(user=request.user, subject=subject[:160])
            TicketMessage.objects.create(ticket=ticket, author=request.user, body=body)
            return redirect('ticket_detail', ticket_id=ticket.pk)
    return render(request, 'shop/tickets.html', {'tickets': request.user.tickets.all()})


@login_required
def ticket_detail(request, ticket_id):
    ticket = get_object_or_404(Ticket.objects.prefetch_related('messages__author'), pk=ticket_id, user=request.user)
    if request.method == 'POST' and ticket.status != Ticket.Status.CLOSED:
        body = request.POST.get('body', '').strip()
        if body:
            TicketMessage.objects.create(ticket=ticket, author=request.user, body=body)
            ticket.status = Ticket.Status.OPEN
            ticket.save(update_fields=['status', 'updated_at'])
        return redirect('ticket_detail', ticket_id=ticket.pk)
    return render(request, 'shop/ticket_detail.html', {'ticket': ticket})


def error_404(request, exception):
    return render(request, 'shop/error.html', {'code': 404, 'message': 'صفحه‌ای که دنبالش هستید پیدا نشد.'}, status=404)


def error_500(request):
    logger.error('Unhandled server error while processing request path %s', request.path)
    return render(request, 'shop/error.html', {'code': 500, 'message': 'مشکلی پیش آمد. لطفاً دوباره تلاش کنید.'}, status=500)
