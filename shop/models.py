import uuid
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField('نام دسته', max_length=100)
    slug = models.SlugField(unique=True, allow_unicode=True, blank=True)
    description = models.TextField('توضیحات', blank=True)
    image_url = models.URLField('آدرس تصویر', blank=True)
    is_active = models.BooleanField('فعال', default=True)
    sort_order = models.PositiveIntegerField('ترتیب نمایش', default=0)

    class Meta:
        ordering = ['sort_order', 'name']
        verbose_name = 'دسته‌بندی'
        verbose_name_plural = 'دسته‌بندی‌ها'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products', verbose_name='دسته‌بندی')
    name = models.CharField('نام محصول', max_length=180)
    slug = models.SlugField(unique=True, allow_unicode=True, blank=True)
    sku = models.CharField('کد کالا', max_length=40, unique=True)
    description = models.TextField('توضیحات')
    price = models.PositiveBigIntegerField('قیمت (تومان)', validators=[MinValueValidator(1)])
    weight_grams = models.DecimalField('وزن (گرم)', max_digits=7, decimal_places=3, default=0)
    gold_purity = models.CharField('عیار', max_length=20, default='۱۸ عیار')
    stock = models.PositiveIntegerField('موجودی', default=0)
    image_url = models.URLField('آدرس تصویر', blank=True)
    is_featured = models.BooleanField('پیشنهاد ویژه', default=False)
    is_active = models.BooleanField('قابل فروش', default=True)
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)

    class Meta:
        ordering = ['-is_featured', '-created_at']
        verbose_name = 'محصول'
        verbose_name_plural = 'محصولات'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class BlogPost(models.Model):
    title = models.CharField('عنوان', max_length=200)
    slug = models.SlugField(unique=True, allow_unicode=True, blank=True)
    excerpt = models.CharField('خلاصه', max_length=280)
    body = models.TextField('متن مقاله')
    image_url = models.URLField('آدرس تصویر', blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='نویسنده')
    is_published = models.BooleanField('منتشر شده', default=False)
    published_at = models.DateTimeField('زمان انتشار', null=True, blank=True)

    class Meta:
        ordering = ['-published_at', '-id']
        verbose_name = 'مقاله وبلاگ'
        verbose_name_plural = 'مقالات وبلاگ'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class CustomerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='customer_profile')
    phone = models.CharField('شماره موبایل', max_length=20, blank=True)
    address = models.TextField('نشانی پیش‌فرض', blank=True)
    postal_code = models.CharField('کد پستی', max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'پروفایل مشتری'
        verbose_name_plural = 'بانک مشتریان'

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'در انتظار پرداخت'
        PAID = 'paid', 'پرداخت شده'
        PROCESSING = 'processing', 'در حال آماده‌سازی'
        SHIPPED = 'shipped', 'ارسال شده'
        DELIVERED = 'delivered', 'تحویل شده'
        CANCELLED = 'cancelled', 'لغو شده'

    class PaymentStatus(models.TextChoices):
        UNPAID = 'unpaid', 'پرداخت نشده'
        PAID = 'paid', 'موفق'
        FAILED = 'failed', 'ناموفق'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='orders', verbose_name='مشتری')
    tracking_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False, verbose_name='کد پیگیری')
    status = models.CharField('وضعیت سفارش', max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_status = models.CharField('وضعیت پرداخت', max_length=12, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID)
    payment_authority = models.CharField('شناسه درگاه', max_length=64, blank=True)
    payment_authority_created_at = models.DateTimeField('زمان درخواست درگاه', null=True, blank=True)
    payment_ref_id = models.CharField('شماره مرجع پرداخت', max_length=64, blank=True)
    total = models.PositiveBigIntegerField('جمع کل (تومان)', default=0)
    full_name = models.CharField('نام گیرنده', max_length=120)
    phone = models.CharField('موبایل گیرنده', max_length=20)
    address = models.TextField('نشانی ارسال')
    postal_code = models.CharField('کد پستی', max_length=20, blank=True)
    created_at = models.DateTimeField('ثبت سفارش', auto_now_add=True)
    updated_at = models.DateTimeField('آخرین به‌روزرسانی', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'سفارش'
        verbose_name_plural = 'سفارش‌ها'

    def __str__(self):
        return f'سفارش {str(self.tracking_code)[:8]}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='محصول')
    quantity = models.PositiveSmallIntegerField('تعداد', validators=[MinValueValidator(1)])
    unit_price = models.PositiveBigIntegerField('قیمت واحد (تومان)')

    def __str__(self):
        return f'{self.product} × {self.quantity}'


class Wishlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wishlist_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'product'], name='unique_user_wishlist_product')]
        verbose_name = 'علاقه‌مندی'
        verbose_name_plural = 'علاقه‌مندی‌ها'


class Ticket(models.Model):
    class Status(models.TextChoices):
        OPEN = 'open', 'باز'
        ANSWERED = 'answered', 'پاسخ داده شده'
        CLOSED = 'closed', 'بسته'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tickets', verbose_name='مشتری')
    subject = models.CharField('موضوع', max_length=160)
    status = models.CharField('وضعیت', max_length=12, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField('ایجاد', auto_now_add=True)
    updated_at = models.DateTimeField('به‌روزرسانی', auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'تیکت پشتیبانی'
        verbose_name_plural = 'تیکت‌های پشتیبانی'

    def __str__(self):
        return self.subject


class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='messages')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    body = models.TextField('پیام')
    created_at = models.DateTimeField('زمان ارسال', auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'پیام تیکت'
        verbose_name_plural = 'پیام‌های تیکت'


class ContactMessage(models.Model):
    name = models.CharField('نام', max_length=120)
    contact = models.CharField('راه ارتباطی', max_length=180)
    body = models.TextField('پیام')
    created_at = models.DateTimeField('زمان دریافت', auto_now_add=True)
    is_read = models.BooleanField('بررسی شده', default=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'پیام تماس با ما'
        verbose_name_plural = 'پیام‌های تماس با ما'

    def __str__(self):
        return f'{self.name} - {self.created_at:%Y-%m-%d}'
