import tempfile
import unittest
from pathlib import Path
from src.config import Config
from src.tool_adapter import ToolAdapter
from src.response_validation import unsupported_delivery_time


class SubmissionChecks(unittest.TestCase):
    def test_delivery_clock_claim_requires_explicit_coverage(self):
        sources=[{'section_id':'DEL-1','text':'Standard delivery takes 3 to 5 business days.'}]
        self.assertTrue(unsupported_delivery_time('Can I schedule a delivery at midnight?',sources))
        self.assertTrue(unsupported_delivery_time('Is delivery available at 11 pm?',sources))
        self.assertFalse(unsupported_delivery_time('Can I schedule delivery at midnight?',
            [{'text':'Midnight delivery is available for this service.'}]))
        self.assertFalse(unsupported_delivery_time('How many days does delivery take?',sources))

    def test_real_ticket_tool_storage_isolated_and_durable(self):
        config=Config.load()
        if not config.dataset.exists():
            self.skipTest('External dataset absent. Set DATASET_DIR for ticket storage tests.')
        original=config.dataset/'tools/tickets_created.csv'
        before=original.read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            a=ToolAdapter(config.dataset,root/'a/journal.json',root/'a/tickets.csv')
            b=ToolAdapter(config.dataset,root/'b/journal.json',root/'b/tickets.csv')
            result=a.ticket('same','Synthetic evaluation storage isolation regression',None,'human_review')
            self.assertTrue(result['created'])
            again=ToolAdapter(config.dataset,root/'a/journal.json',root/'a/tickets.csv')
            self.assertEqual(again.ticket('same','Synthetic repeated turn',None,'human_review'),result)
            self.assertFalse((root/'b/tickets.csv').exists())
            self.assertNotEqual(b.module._TICKETS,a.module._TICKETS)
        self.assertEqual(original.read_bytes(),before)
