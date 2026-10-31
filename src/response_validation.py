"""Bounded refund-response checks; policy values still come only from model context."""
import re
from .dates import dates_in


def answer_errors(value, sources, question, order_id, facts):
    errors=refund_errors(value,sources,question,order_id)
    reply=str(value.get('reply') or '')
    expected=facts.get('requested_refund_deadline',{})
    if not expected and re.search(r'refund|रिफ[़]?ंड',question,re.I) and len(facts.get('refunds',[]))==1:
        expected=facts['refunds'][0]
    refund_query=bool(re.search(r'refund|रिफ[़]?ंड',question,re.I))
    if refund_query and not expected and facts.get('return_initiation_due') and value.get('decision') in ('answer','clarify'):
        if facts['return_initiation_due'] not in dates_in(reply):
            errors.append('Refund has not been recorded as initiated. Explain the supplied return_initiation_due calendar date from pickup/Plus facts; do not ignore it or invent initiation.')
    if expected and value.get('decision') in ('answer','clarify'):
        if re.search(r'\?|बताइ|bata|which|कौन',reply,re.I) and re.search(r'payment method|पेमेंट मेथड|भुगतान.{0,15}(?:तरीक|माध्यम)|UPI.{0,25}(?:card|कार्ड)',reply,re.I):
            errors.append('The refund method is already supplied/verified; do not ask for it again.')
        keys=('latest',) if re.search(r'latest|last date|अंतिम|आखिरी',question,re.I) else ('earliest','latest')
        required={str(expected[k]) for k in keys if expected.get(k)}
        if required and not required.issubset(dates_in(reply)):
            errors.append('Use the supplied computed earliest/latest calendar dates, not only a day range. Do not ask again for a verified payment method or initiation date.')
    if re.search(r'not.{0,15}home|absent|घर.{0,15}नहीं|ghar.{0,15}nahi',question,re.I) and re.search(r'neighbou?r|पड़ोस|pados',reply,re.I):
        errors.append('Do not offer neighbour delivery. Explain supplied failed-attempt/SMS policy DEL-3 instead.')
    return errors


def unsupported_delivery_time(question, sources):
    """Specific clock/slot promises require explicit coverage, including negative promises."""
    if not re.search(r'deliver|डिलीवरी|delivery|डिलिवरी', question, re.I):
        return False
    requested = re.findall(r'\b(?:midnight|noon|\d{1,2}(?::\d{2})?\s*(?:am|pm))\b|आधी रात|मध्यरात्रि', question, re.I)
    context = ' '.join(s.get('text','') for s in sources).lower()
    return any(token.lower() not in context for token in requested)


def refund_errors(value, sources, question, order_id=None):
    if not any(s.get('section_id') == 'REF-2' for s in sources):
        return []  # no injection of policy/evidence absent from actual supplied context
    text = str(value.get('reply') or '')
    lower = text.lower()
    if not re.search(r'refund|रिफंड|रिफ़ंड', question, re.I):
        return []
    errors = []
    # A stated numeric duration must retain its unit and the policy's starting event.
    duration = re.search(r'[0-9०-९].{0,20}(?:days?|दिन|दिवस|hours?|घंट|ghant|din)|(?:UPI|card|कार्ड).{0,30}[0-9०-९]', text, re.I)
    if duration:
        if not re.search(r'initiat|शुरू|आरंभ|प्रारंभ|shuru|aarambh', lower):
            errors.append('State that receipt timing is counted after refund initiation, in the response language.')
        if not re.search(r'\bhours?\b|घंट|ghant', lower) or re.search(r'\bdays?\b|दिन|दिवस|\bdin\b|\bcard\b|कार्ड|\bupi\b', lower):
            if not re.search(r'business\s+days?|working\s+days?|कामकाजी\s*दिन|कार्य\s*दिवस|कार्यकारी\s*दिन|व्यावसायिक\s*दिन|kaam\w*\s+(?:ke\s+)?din|business\s+din|working\s+din', lower):
                errors.append('Preserve business-day units for day-based refund timelines; hours-based Wallet timing stays in hours.')
    general_timing = not order_id and re.search(r'refund|रिफंड|रिफ़ंड', question, re.I) and re.search(r'long|fast|when|time|कब|कितन|समय|kab|kitn', question, re.I)
    if general_timing and re.search(r'order|ऑर्डर|आर्डर|item|आइटम|सामान|product|उत्पाद', text, re.I) and re.search(r'\?|बताइ|बताएं|bata|share|provide|which|कौन', text, re.I):
        errors.append('For general refund timing ask only payment method, not item/order details.')
    return errors
