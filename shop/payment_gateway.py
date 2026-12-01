"""Payment gateway adapter. Demo is safe for local development; Zarinpal uses its official API."""
import json
import urllib.error
import urllib.request
from django.conf import settings


class GatewayError(Exception):
    pass


class ZarinpalGateway:
    api = 'https://payment.zarinpal.com/pg/v4/payment'

    @classmethod
    def _post(cls, path, payload):
        data = json.dumps(payload).encode('utf-8')
        request = urllib.request.Request(f'{cls.api}/{path}.json', data=data, headers={'Content-Type': 'application/json', 'Accept': 'application/json'})
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                return json.loads(response.read().decode('utf-8'))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise GatewayError('ارتباط با درگاه پرداخت برقرار نشد.') from exc

    @classmethod
    def start(cls, order, callback_url):
        merchant_id = settings.ZARINPAL_MERCHANT_ID
        if not merchant_id:
            raise GatewayError('شناسه پذیرنده زرین‌پال در تنظیمات سرور وارد نشده است.')
        # Store prices are in toman; Zarinpal API amount is in rial.
        response = cls._post('request', {
            'merchant_id': merchant_id,
            'amount': int(order.total) * 10,
            'callback_url': callback_url,
            'description': f'پرداخت سفارش دست‌آهنین {str(order.tracking_code)[:8]}',
            'metadata': {'mobile': order.phone, 'email': order.user.email},
        })
        data = response.get('data', {})
        if data.get('code') != 100 or not data.get('authority'):
            raise GatewayError('درگاه درخواست پرداخت را نپذیرفت.')
        return data['authority'], f"https://payment.zarinpal.com/pg/StartPay/{data['authority']}"

    @classmethod
    def verify(cls, order, authority):
        if authority != order.payment_authority or not settings.ZARINPAL_MERCHANT_ID:
            return False, ''
        response = cls._post('verify', {'merchant_id': settings.ZARINPAL_MERCHANT_ID, 'amount': int(order.total) * 10, 'authority': authority})
        data = response.get('data', {})
        return data.get('code') in (100, 101), str(data.get('ref_id', ''))
