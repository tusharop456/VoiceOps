"""Customer-owned topic/language state, distinct from stored order facts."""
import re


def language(text, previous='en'):
    if re.search(r'(?:reply|respond|answer|speak).{0,15}(?:in )?english', text, re.I):
        return 'en'
    if re.search(r'(?:reply|respond|answer|speak).{0,15}hinglish', text, re.I):
        return 'hi-en'
    if re.search(r'(?:reply|respond|answer|speak).{0,15}hindi', text, re.I):
        return 'hi'
    if re.search('[\u0900-\u097f]', text):
        return 'hi'
    if re.search(r'\b(mera|mujhe|hai|hain|chahiye|karo|karein|nahi|batao|hua|milega|milegi|kya|kab)\b', text, re.I):
        return 'hi-en'
    if re.search(r'\b(my|the|please|what|where|approve|replacement|order status|human)\b', text, re.I):
        return 'en'
    return previous


def topic(text, previous='general'):
    for name, pattern in (
        ('payment', r'payment|charged|deducted|भुगतान|पैसे कट'),
        ('damage', r'damag|defect|broken|crack|torn|wrong item|kharab|toot|खराब|टूट|गलत सामान'),
        ('refund', r'refund|रिफ[़]?ंड'),
        ('cancellation', r'cancel|कैंसिल'),
        ('return', r'return|वापस'),
        ('status', r'\bstatus\b|where.{0,20}order|track|delivered|कहाँ|कहां|स्थिति|kab aayega'),
    ):
        if re.search(pattern, text, re.I):
            return name
    return previous


def item(text, order, previous=None, damage=False):
    if not order:
        return None
    matches = []
    words = set(re.findall(r'\w+', text.lower())) - {'my', 'the', 'item', 'order', 'grey', 'green'}
    for row in order.get('items', []):
        if row['sku'].lower() in text.lower():
            return row['sku']
        overlap = words & set(re.findall(r'\w+', row['title'].lower()))
        if overlap:
            matches.append((len(overlap), row['sku']))
    if matches:
        matches.sort(reverse=True)
        if len(matches) == 1 or matches[0][0] > matches[1][0]:
            return matches[0][1]
    if previous:
        return previous
    if damage:
        return order.get('damage_sku') or (order['items'][0]['sku'] if len(order.get('items', [])) == 1 else None)
    return None


def say(lang, en, hi, hinglish):
    return {'en': en, 'hi': hi, 'hi-en': hinglish}[lang]
