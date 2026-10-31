"""Official Gemini SDK only. No offline substitute in production."""
import json
import time
import random
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


class BudgetExceeded(RuntimeError):
    pass


def agent_schema(payload):
    """Constrain citation syntax to actual supplied IDs; this does not prove entailment."""
    if payload.get('mode') not in ('baseline','rag'):return None
    ids=[c['section_id'] for c in payload.get('sources',[])]
    evidence={'type':'array','items':{'type':'string'}}
    if ids:evidence['items']['enum']=ids
    else:evidence['maxItems']=0
    arguments={k:{'type':'string'} for k in ('start_date','method','category','delivered_on','placed_at')}
    arguments.update({k:{'type':'number'} for k in ('days','item_total','subtotal','discount','minimum','pickup_fee')})
    return {'type':'object','properties':{
        'reply':{'type':'string'},'decision':{'type':'string','enum':['answer','clarify','refuse','escalate']},
        'evidence':evidence,'answer_supported_by_context':{'type':'boolean'},
        'selected_item':{'type':['string','null']},'issue':{'type':'string'},'pending_question':{'type':['string','null']},
        'calculations':{'type':'array','maxItems':4,'items':{'type':'object','properties':{
            'operation':{'type':'string','enum':['business_deadline','refund_deadline','return_deadline','partial_refund']},
            'arguments':{'type':'object','properties':arguments}},'required':['operation','arguments']}}},
        'required':['reply','decision','evidence','answer_supported_by_context']}


def retry_delay(headers, fallback):
    value = (headers or {}).get('retry-after')
    if value:
        try:
            return max(0, float(value))
        except ValueError:
            try:
                return max(0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
            except (ValueError, TypeError):
                pass
    return fallback


class Gemini:
    def __init__(self, config, max_requests=100):
        config.require_api(model=False)
        from google import genai
        from google.genai import types
        self.config = config
        self.client = genai.Client(api_key=config.key, http_options=types.HttpOptions(
            timeout=int(config.timeout * 1000), retry_options=types.HttpRetryOptions(attempts=1)))
        self.requests = 0
        self.max_requests = max_requests
        self.last_request = 0.0

    def close(self):
        self.client.close()

    def _call(self, fn):
        for attempt in range(self.config.attempts):
            if self.requests >= self.max_requests:
                raise BudgetExceeded(f'Gemini local request budget exhausted ({self.requests}/{self.max_requests} attempts). No further Gemini requests will be sent in this process. The operator must explicitly configure a new budget; restarting loses in-memory conversation state.')
            time.sleep(max(0, self.config.interval - (time.monotonic() - self.last_request)))
            self.requests += 1
            self.last_request = time.monotonic()
            try:
                return fn()
            except Exception as exc:
                code = getattr(exc, 'code', None)
                try:
                    code = int(code)
                except (ValueError, TypeError):
                    code = None
                transient = (code in (408, 429, 500, 502, 503, 504)
                    or isinstance(exc, (TimeoutError, ConnectionError))
                    or (type(exc).__module__.startswith('httpx') and type(exc).__name__ in
                        ('ReadTimeout', 'ConnectTimeout', 'WriteTimeout', 'PoolTimeout', 'ConnectError', 'ReadError')))
                # Never print provider exception bodies: they can include request contents.
                if not transient or attempt + 1 == self.config.attempts:
                    kind = 'authentication/access' if code in (401, 403) else 'quota/rate limit' if code == 429 else 'request/network'
                    raise RuntimeError(f'Gemini {kind} failure (status {code or "unavailable"}); no fallback used.') from None
                response = getattr(exc, 'response', None)
                delay = retry_delay(getattr(response, 'headers', {}), 2 ** attempt + random.random())
                if delay > 60:
                    raise RuntimeError('Gemini requested a retry after more than 60 seconds; stop and resume later.') from None
                time.sleep(delay)

    def models(self):
        # Iteration (and thus pagination) occurs under the retry/error boundary.
        return self._call(lambda: [m.name for m in self.client.models.list(config={'page_size': 1000})])

    def generate(self, system, payload):
        self.config.require_api()
        from google.genai import types
        response = self._call(lambda: self.client.models.generate_content(
            model=self.config.model, contents=json.dumps(payload, ensure_ascii=False),
            config=types.GenerateContentConfig(system_instruction=system,
                response_mime_type='application/json', temperature=0,
                response_json_schema=agent_schema(payload),
                max_output_tokens=2048)))
        try:
            value = json.loads(response.text or '')
            if not isinstance(value, dict):
                raise ValueError()
            return value
        except (ValueError, TypeError):
            raise RuntimeError('Gemini returned empty/invalid JSON; no answer fabricated.') from None
