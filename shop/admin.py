from django.contrib import admin
from .models import BlogPost, Category, ContactMessage, CustomerProfile, Order, OrderItem, Product, Ticket, TicketMessage, Wishlist

admin.site.site_header = 'مدیریت طلا و جواهرات دست آهنین'
admin.site.site_title = 'پنل مدیریت دست آهنین'
admin.site.index_title = 'مرکز مدیریت فروشگاه'


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'sort_order')
    list_editable = ('is_active', 'sort_order')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category', 'price', 'stock', 'is_featured', 'is_active')
    list_filter = ('category', 'is_active', 'is_featured', 'gold_purity')
    list_editable = ('price', 'stock', 'is_featured', 'is_active')
    search_fields = ('name', 'sku', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_per_page = 30


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'is_published', 'published_at')
    list_filter = ('is_published', 'published_at')
    search_fields = ('title', 'excerpt', 'body')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(CustomerProfile)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'created_at')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'phone', 'user__email')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'unit_price')
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('tracking_code', 'user', 'status', 'payment_status', 'total', 'created_at')
    list_filter = ('status', 'payment_status', 'created_at')
    search_fields = ('tracking_code', 'user__username', 'full_name', 'phone')
    readonly_fields = ('tracking_code', 'total', 'created_at', 'updated_at')
    inlines = (OrderItemInline,)
    list_per_page = 30


class TicketMessageInline(admin.TabularInline):
    model = TicketMessage
    extra = 0
    readonly_fields = ('created_at',)
    can_delete = False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('subject', 'user', 'status', 'updated_at')
    list_filter = ('status', 'updated_at')
    search_fields = ('subject', 'user__username', 'messages__body')
    inlines = (TicketMessageInline,)


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'product__name')


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    list_editable = ('is_read',)
    search_fields = ('name', 'contact', 'body')
