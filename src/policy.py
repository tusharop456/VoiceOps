"""Deterministic calculations, compiled from identified supplied policy sections."""
import re
import json
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from .dataset import rows
from .retrieval import ingest

TODAY = date(2026, 10, 20)


class Policy:
    def __init__(self, root):
        self.sections = {c['section_id']: c for c in ingest(root)}
        self.holidays = {date.fromisoformat(r['date']) for r in rows(root, 'data/holidays.csv')}
        self.windows = {}
        for line in self.sections['RET-2']['text'].splitlines():
            match = re.search(r'\|\s*(\d+) days\s*\|\s*`([^`]+)`', line)
            if match:
                self.windows[match[2]] = int(match[1])
        legacy = self.sections['RET-3']['text']
        self.legacy_days = int(re.search(r'earlier (\d+)-day', legacy)[1])
        self.cutover = date.fromisoformat(self.sections['RET-3']['effective_from'])
        self.refund_days = {}
        aliases = {'UPI': 'upi', 'Credit or debit card': 'card', 'Net banking': 'netbanking',
                   'Bank transfer (NEFT) for cash-on-delivery orders': 'cod_bank'}
        for line in self.sections['REF-2']['text'].splitlines():
            bits = [x.strip() for x in line.split('|')]
            if len(bits) >= 3 and bits[1] in aliases:
                nums = re.findall(r'\d+', bits[2])
                self.refund_days[aliases[bits[1]]] = tuple(map(int, nums))

    def add_business(self, start, days):
        current = date.fromisoformat(str(start)[:10])
        while days:
            current += timedelta(days=1)
            if current.weekday() != 6 and current not in self.holidays:
                days -= 1
        return current

    def business_between(self, start, end=TODAY):
        current = date.fromisoformat(str(start)[:10])
        end = date.fromisoformat(str(end)[:10])
        count = 0
        while current < end:
            current += timedelta(days=1)
            count += current.weekday() != 6 and current not in self.holidays
        return count

    def escalation_reasons(self, text, order=None, facts=None, topic=None, selected_item=None):
        reasons = []
        patterns = {
            'safety': r'swelling|burning smell|sparks|injury|battery.{0,20}(?:swell|phool)|जलने|चिंगारी|सूज|फूल गई',
            'human_requested': r'human (?:agent|please|colleague)|(?:connect|speak|talk).{0,20}(?:human|person)|insaan|इंसान|मानव|agent se baat',
            'legal': r'legal action|consumer court|police complaint|consumer forum|कानूनी|पुलिस|अदालत',
            'unrecognized_activity': r'(?:did not|didn.t|never).{0,20}(?:place|make|order|pay)|unauthori[sz]ed (?:order|payment)|maine.{0,25}(?:order|payment).{0,15}nahi',
        }
        for reason, pattern in patterns.items():
            if re.search(pattern, text, re.I):
                reasons.append(reason)
        threshold = int(re.search(r'₹([\d,]+)', self.sections['ESC-1']['text'])[1].replace(',', ''))
        damage_words = r'damag|defect|wrong|broken|crack|torn|kharab|toot|खराब|टूट|गलत'
        if not order and re.search(damage_words,text,re.I):
            # Explicit caller SKU is public catalog data, not an unverified private order.
            for sku in re.findall(r'\b[A-Z]{3}-\d{4}\b',text.upper()):
                public=self.sections.get('products.csv:'+sku)
                if public and int(json.loads(public['text'])['price_inr'])>threshold:
                    reasons.append('high_value_damage');break
        if order:
            if order.get('contacts_last_7_days', 0) >= 2:
                reasons.append('repeat_contact')
            if topic == 'damage' or re.search(damage_words, text, re.I):
                affected = [i for i in order.get('items', []) if i['sku'] == (selected_item or order.get('damage_sku'))]
                if not affected and len(order.get('items', [])) == 1:
                    affected = order['items']
                if any(i['unit_price_inr'] > threshold for i in affected):
                    reasons.append('high_value_damage')
            if topic == 'refund' and any(r['escalate_overdue'] for r in (facts or {}).get('refunds', [])):
                reasons.append('overdue_refund')
        return reasons

    def return_window(self, category, delivered, placed):
        if category not in self.windows:
            return None
        days = self.windows[category]
        if category == 'electronics' and date.fromisoformat(delivered) < self.cutover:
            days = self.legacy_days
        if category == 'fashion':
            festive = self.sections['RET-8']['text']
            dates = re.findall(r'\d{2} October', festive)
            year = int(re.search(r'October (\d{4})', festive)[1])
            start, end = [date(year, 10, int(s[:2])) for s in dates]
            if start <= date.fromisoformat(placed[:10]) <= end:
                days = int(re.search(r'within (\d+) days', festive)[1])
        return days

    @staticmethod
    def partial_refund(item_total, subtotal, discount, minimum, pickup_fee=0):
        item, total, coupon = map(lambda x: Decimal(str(x)), (item_total, subtotal, discount))
        if total <= 0 or not 0 <= item <= total:
            raise ValueError('Invalid refund amounts')
        share = coupon * item / total
        clawback = coupon - share if total - item < Decimal(str(minimum)) else Decimal(0)
        return int(max(Decimal(0), item - share - clawback - Decimal(str(pickup_fee))).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

    def facts(self, order):
        if not order:
            return {}
        result = {'reference_date': str(TODAY), 'returns': [], 'refunds': []}
        delivered = order.get('delivered_on')
        if delivered:
            for item in order.get('items', []):
                days = self.return_window(item['return_category'], delivered, order['placed_at'])
                deadline = date.fromisoformat(delivered) + timedelta(days=days) if days else None
                result['returns'].append({'sku': item['sku'], 'line_no': item['line_no'], 'window_days': days,
                    'deadline': str(deadline) if deadline else None, 'within_window': bool(deadline and TODAY <= deadline)})
        for kind in ('return', 'cancellation', 'rto'):
            start = order.get(f'{kind}_refund_initiated_on')
            method = order.get(f'{kind}_refund_method')
            if start and method in self.refund_days:
                low, high = self.refund_days[method]
                maximum = self.add_business(start, high)
                result['refunds'].append({'kind': kind, 'method': method, 'initiated_on': start,
                    'completed_on': order.get(f'{kind}_refund_completed_on'), 'rrn': order.get(f'{kind}_rrn'),
                    'earliest': str(self.add_business(start, low)),
                    'latest': str(maximum), 'overdue_business_days': self.business_between(maximum),
                    'escalate_overdue': self.business_between(maximum) > 3 and not order.get(f'{kind}_refund_completed_on')})
        pickup = order.get('return_pickup_on')
        if pickup:
            result['return_initiation_due'] = pickup if order.get('is_plus') else str(self.add_business(pickup, 2))
        line = order.get('return_line_no')
        quantity = order.get('return_qty')
        if line and quantity:
            item = next((i for i in order.get('items', []) if i['line_no'] == line), None)
            if item:
                reason = str(order.get('return_reason') or '').lower()
                fee = 0
                if item['return_category'] == 'fashion' and not order.get('is_plus') and reason in ('change_of_mind', 'change of mind'):
                    fee = int(re.search(r'₹(\d+)', self.sections['RET-6']['text'])[1])
                result['calculated_item_refund_inr'] = self.partial_refund(
                    item['unit_price_inr'] * quantity, order['subtotal_inr'],
                    order.get('coupon_discount_inr') or 0, order.get('coupon_min_order_inr') or 0, fee)
        return result

    def calculate(self, request):
        """Small, allowlisted pure calculator; cannot look up orders or mutate anything."""
        op = request.get('operation')
        args = request.get('arguments', {})
        if op == 'business_deadline':
            days = int(args['days'])
            if not 0 <= days <= 366:
                raise ValueError('Business day count out of range')
            return {'date': str(self.add_business(args['start_date'], days)), 'evidence': ['KB-00.3']}
        if op == 'refund_deadline':
            method = args['method']
            if method in ('wallet', 'cod_wallet'):
                return {'maximum_hours': 2, 'evidence': ['REF-2']}
            low, high = self.refund_days[method]
            return {'earliest': str(self.add_business(args['start_date'], low)),
                    'latest': str(self.add_business(args['start_date'], high)), 'evidence': ['REF-2', 'KB-00.3']}
        if op == 'return_deadline':
            days = self.return_window(args['category'], args['delivered_on'], args['placed_at'])
            return {'window_days': days, 'deadline': str(date.fromisoformat(args['delivered_on']) + timedelta(days=days)) if days else None,
                    'evidence': ['RET-2', 'RET-3', 'RET-8']}
        if op == 'partial_refund':
            values = [args[k] for k in ('item_total', 'subtotal', 'discount', 'minimum')]
            return {'amount_inr': self.partial_refund(*values, pickup_fee=args.get('pickup_fee', 0)), 'evidence': ['REF-4', 'RET-6']}
        raise ValueError('Unsupported calculator operation')

    @staticmethod
    def calendar_reply(facts, lang):
        """Safe rendering of computed facts if a model revision still omits a deadline."""
        from .conversation import say
        deadline=facts.get('requested_refund_deadline')
        if not deadline and len(facts.get('refunds',[]))==1:deadline=facts['refunds'][0]
        if deadline and deadline.get('earliest') and deadline.get('latest'):
            low,high=deadline['earliest'],deadline['latest']
            return say(lang,
                f'After refund initiation, the expected receipt range is {low} to {high}, calculated in business days.',
                f'रिफंड शुरू होने के बाद, कामकाजी दिनों की गणना के अनुसार पैसे {low} से {high} के बीच आने चाहिए।',
                f'Refund shuru hone ke baad, business days ki ginti ke hisaab se paise {low} se {high} ke beech aane chahiye.')
        if facts.get('return_initiation_due') and not facts.get('refunds'):
            due=facts['return_initiation_due']
            return say(lang,
                f'Refund initiation is not recorded yet. Based on the pickup and membership facts, it should be initiated by {due}; this is not confirmation that it has been issued.',
                f'रिफंड शुरू होने का रिकॉर्ड अभी नहीं है। पिकअप और सदस्यता की जानकारी के अनुसार इसे {due} तक शुरू होना चाहिए; यह रिफंड जारी होने की पुष्टि नहीं है।',
                f'Refund shuru hone ka record abhi nahi hai. Pickup aur membership ke hisaab se {due} tak shuru hona chahiye; yeh refund issue hone ki confirmation nahi hai.')
        return None
