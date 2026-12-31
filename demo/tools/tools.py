"""Fictional, read-only adapter fixture. No account or provider access."""
import json
from pathlib import Path


def lookup_order(order_id, verification_value=None):
    data = json.loads((Path(__file__).parents[1] / 'orders.json').read_text(encoding='utf-8'))
    order = data['orders'].get(order_id)
    customer = data['customers'][order['customer_id']] if order else None
    if not customer or verification_value != customer['delivery_pincode']:
        return {'verified': False}
    return {
        'verified': True,
        'customer_id': order['customer_id'],
        **customer,
        'product': data['products'][order['product_id']],
        'status': order['status'],
    }
