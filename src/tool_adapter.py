import importlib.util
import json
from pathlib import Path
from .config import ROOT


class ToolAdapter:
    def __init__(self, dataset, journal=None, ticket_path=None):
        spec = importlib.util.spec_from_file_location('voiceops_supplied_tools', Path(dataset) / 'tools/tools.py')
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        if ticket_path is not None:
            ticket_path = Path(ticket_path).resolve()
            ticket_path.parent.mkdir(parents=True, exist_ok=True)
            self.module._TICKETS = str(ticket_path)
        self.journal = Path(journal or ROOT / 'outputs/ticket_journal.json')

    def lookup(self, order_id, proof=None):
        result = self.module.lookup_order(order_id, verification_value=proof)
        # These values are unnecessary for support and never enter model context.
        for key in ('delivery_pincode', 'customer_id', 'customer_first_name', 'phone', 'email'):
            result.pop(key, None)
        return result

    def ticket(self, key, summary, order_id, reason):
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        journal = json.loads(self.journal.read_text()) if self.journal.exists() else {}
        if key in journal:
            # Unknown outcome must be manually reconciled, never retried blindly.
            return journal[key]
        pending = {'created': False, 'error': 'Ticket outcome uncertain; manual reconciliation required.'}
        journal[key] = pending
        self._save(journal)
        try:
            result = self.module.create_ticket(summary=summary, order_id=order_id,
                                               reason=reason, intent='customer_support')
        except OSError:
            result = pending
        journal[key] = result
        self._save(journal)
        return result

    def _save(self, data):
        temporary = self.journal.with_suffix('.tmp')
        temporary.write_text(json.dumps(data), encoding='utf-8')
        temporary.replace(self.journal)
