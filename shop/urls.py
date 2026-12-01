from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('shop/', views.product_list, name='products'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('journal/', views.blog_list, name='blog'),
    path('journal/<slug:slug>/', views.blog_detail, name='blog_detail'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:product_id>/', views.cart_update, name='cart_update'),
    path('checkout/', views.checkout, name='checkout'),
    path('payment/<int:order_id>/', views.payment, name='payment'),
    path('payment/<int:order_id>/callback/', views.payment_callback, name='payment_callback'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='shop/login.html', redirect_authenticated_user=True), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('account/', views.account, name='account'),
    path('account/orders/', views.order_list, name='orders'),
    path('account/orders/<uuid:tracking_code>/', views.order_detail, name='order_detail'),
    path('account/wishlist/', views.wishlist, name='wishlist'),
    path('account/wishlist/<int:product_id>/toggle/', views.wishlist_toggle, name='wishlist_toggle'),
    path('account/tickets/', views.ticket_list, name='tickets'),
    path('account/tickets/<int:ticket_id>/', views.ticket_detail, name='ticket_detail'),
]
