from django.core.management.base import BaseCommand
from django.utils import timezone
from shop.models import BlogPost, Category, Product


class Command(BaseCommand):
    help = 'Create sample categories, products and journal entries for the first run.'

    def handle(self, *args, **options):
        categories = {}
        for name, slug in [('انگشتر', 'rings'), ('گردنبند', 'necklaces'), ('دستبند', 'bracelets'), ('گوشواره', 'earrings')]:
            categories[slug], _ = Category.objects.get_or_create(slug=slug, defaults={'name': name, 'is_active': True})
        items = [
            ('انگشتر مهتاب', 'DA-1001', 'rings', 18450000, '1.850', '۱۸ عیار', 'https://images.unsplash.com/photo-1605100804763-247f67b3557e?auto=format&fit=crop&w=900&q=80'),
            ('گردنبند آذین', 'DA-1002', 'necklaces', 24600000, '2.400', '۱۸ عیار', 'https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?auto=format&fit=crop&w=900&q=80'),
            ('دستبند ترنج', 'DA-1003', 'bracelets', 19800000, '2.100', '۱۸ عیار', 'https://images.unsplash.com/photo-1611652022419-a9419f74343d?auto=format&fit=crop&w=900&q=80'),
            ('گوشواره باران', 'DA-1004', 'earrings', 15200000, '1.500', '۱۸ عیار', 'https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?auto=format&fit=crop&w=900&q=80'),
            ('انگشتر نشان', 'DA-1005', 'rings', 31800000, '3.200', '۱۸ عیار', 'https://images.unsplash.com/photo-1603561591411-07134e71a2a9?auto=format&fit=crop&w=900&q=80'),
            ('گردنبند نیلا', 'DA-1006', 'necklaces', 28700000, '2.700', '۱۸ عیار', 'https://images.unsplash.com/photo-1611591437281-460bfbe1220a?auto=format&fit=crop&w=900&q=80'),
            ('دستبند زرین', 'DA-1007', 'bracelets', 22100000, '2.250', '۱۸ عیار', 'https://images.unsplash.com/photo-1573408301185-9146fe634ad0?auto=format&fit=crop&w=900&q=80'),
            ('گوشواره پرتو', 'DA-1008', 'earrings', 17600000, '1.600', '۱۸ عیار', 'https://images.unsplash.com/photo-1630019852942-f89202989a59?auto=format&fit=crop&w=900&q=80'),
        ]
        for index, (name, sku, category, price, weight, purity, image) in enumerate(items):
            Product.objects.update_or_create(sku=sku, defaults={
                'name': name, 'slug': sku.lower(), 'category': categories[category],
                'description': f'{name} با طراحی دست‌ساز و پرداخت دقیق. دارای ضمانت اصالت و فاکتور رسمی فروش.',
                'price': price, 'weight_grams': weight, 'gold_purity': purity,
                'stock': 5, 'image_url': image, 'is_featured': index < 4, 'is_active': True,
            })
        samples = [
            ('چطور از زیور طلا نگهداری کنیم؟', 'چند عادت ساده می‌تواند درخشش طلا را برای سال‌ها حفظ کند.', 'برای حفظ درخشش زیورآلات، آن‌ها را جدا از هم و در جعبه‌ای نرم نگهداری کنید. هنگام استفاده از عطر و مواد شوینده، زیور را کنار بگذارید. شست‌وشوی ملایم با آب ولرم و پارچه نرم معمولاً برای نظافت روزمره کافی است.'),
            ('راهنمای انتخاب هدیه‌ای ماندگار', 'برای انتخاب هدیه طلا، از سبک روزمره و سلیقه شخصی شروع کنید.', 'هدیه‌ای که با سبک زندگی و سلیقه فرد هماهنگ باشد، بیشتر استفاده می‌شود و خاطره‌ای ماندگار می‌سازد. به رنگ طلای محبوب، اندازه زیورهای روزمره و موقعیت هدیه توجه کنید.'),
            ('عیار طلا به زبان ساده', 'آشنایی با عیار کمک می‌کند انتخابی آگاهانه‌تر داشته باشید.', 'عیار نشان می‌دهد از هر هزار بخش آلیاژ، چه مقدار طلای خالص وجود دارد. طلای ۱۸ عیار از ۷۵۰ بخش طلا در هر هزار بخش ساخته شده است. فاکتور معتبر باید مشخصات و وزن قطعه را روشن ثبت کند.'),
        ]
        for index, (title, excerpt, body) in enumerate(samples):
            BlogPost.objects.get_or_create(slug=f'guide-{index + 1}', defaults={
                'title': title, 'excerpt': excerpt, 'body': body, 'is_published': True,
                'published_at': timezone.now(),
            })
        self.stdout.write(self.style.SUCCESS('Demo catalog ready: 4 categories, 8 products, 3 articles.'))
