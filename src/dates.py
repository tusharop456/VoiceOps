"""Caller-supplied dates only. No private table lookup, practice data or fuzzy guessing."""
import re
from datetime import date

MONTHS = ['january','february','march','april','may','june','july','august','september','october','november','december']
HINDI = ['जनवरी','फ़रवरी','मार्च','अप्रैल','मई','जून','जुलाई','अगस्त','सितंबर','अक्टूबर','नवंबर','दिसंबर']


def dates_in(text):
    for i, name in enumerate(HINDI):text=text.replace(name,MONTHS[i])
    found=set()
    for year,month,day in re.findall(r'\b(20\d{2})-(\d{2})-(\d{2})\b',text):
        try:found.add(date(int(year),int(month),int(day)).isoformat())
        except ValueError:pass
    for day,month,year in re.findall(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+('+'|'.join(MONTHS)+r')\s+(20\d{2})\b',text,re.I):
        try:found.add(date(int(year),MONTHS.index(month.lower())+1,int(day)).isoformat())
        except ValueError:pass
    years=set(re.findall(r'\b20\d{2}\b',text))
    if len(years)==1:
        year=int(next(iter(years)))
        for day,month in re.findall(r'\b(\d{1,2})\s+('+'|'.join(MONTHS)+r')\b',text,re.I):
            try:found.add(date(year,MONTHS.index(month.lower())+1,int(day)).isoformat())
            except ValueError:pass
        for first,last,month in re.findall(r'\b(\d{1,2})\s*(?:to|से|se|aur|and|-)\s*(\d{1,2})\s+('+'|'.join(MONTHS)+r')',text,re.I):
            for day in (first,last):
                try:found.add(date(year,MONTHS.index(month.lower())+1,int(day)).isoformat())
                except ValueError:pass
    return found


def refund_request(text):
    if not re.search(r'refund|रिफ[़]?ंड',text,re.I):return None
    values=dates_in(text)
    if len(values)!=1 or not re.search(r'initiat|start|shuru|शुरू|आरंभ|प्रारंभ',text,re.I):return None
    for method,pattern in [('upi',r'upi|यूपीआई'),('card',r'card|कार्ड'),('netbanking',r'net\s*bank|नेट\s*बैंक'),('wallet',r'wallet|वॉलेट'),('cod_bank',r'neft|bank transfer')]:
        if re.search(pattern,text,re.I):return {'operation':'refund_deadline','arguments':{'method':method,'start_date':next(iter(values))}}
    return None
