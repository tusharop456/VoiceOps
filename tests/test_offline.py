"""All fake model replies in this file are test fixtures, never submission output."""
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from src.agent import Agent, digits
from src.config import Config, ROOT
from src.dataset import rows, extract
from src.evaluation import score, clean_result, normalize, tool_score, evaluate, evaluate_retrieval
from src.llm import Gemini, BudgetExceeded, retry_delay
from src.policy import Policy
from src.retrieval import ingest, permitted, Index
from src.tool_adapter import ToolAdapter

DATA = Config.load().dataset


class FixtureLLM:
    """TEST ONLY. Does not simulate real Gemini quality."""
    def __init__(self, reply=None):
        self.reply = reply or {'reply': 'I do not have enough information; I can offer human help.',
                              'decision': 'refuse', 'issue': 'test fixture', 'evidence': []}
        self.payloads = []
        self.requests = 0

    def generate(self, system, payload):
        self.payloads.append(payload)
        self.requests += 1
        return self.reply.copy()


class FixtureRetrieval:
    def search(self, query, legacy=False):
        self.query = query
        return []


class PublicChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Config(Path(self.temp.name))

    def test_embedding_config_invalidates_cache(self):
        catalog = self.config.dataset / 'data'
        catalog.mkdir()
        (catalog / 'products.csv').write_text('sku,name\nDEMO1,Example mug\n', encoding='utf-8')
        a = Index(self.config).fingerprint
        self.config.embedding_revision = 'different'
        self.assertNotEqual(a, Index(self.config).fingerprint)

    def test_schema_scoring_alternatives_native_dates(self):
        result = {'reply': 'Instant within two hours; २७ अक्टूबर २०२६.', 'decision': 'answer', 'sources': [], 'tool_events': []}
        gold = {'expected_decision': 'answer', 'must_include': 'instant / turant ; 2026-10-27', 'must_not_include': '7 days'}
        checks = score(gold, result)
        self.assertTrue(checks['include_proxy'])
        self.assertTrue(checks['exclude_proxy'])
        self.assertEqual(normalize('27 October 2026'), '2026-10-27')

    def test_archive_traversal_rejected(self):
        archive = Path(self.temp.name) / 'bad.zip'
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('../outside.txt', 'bad')
        with self.assertRaises(ValueError):
            extract(archive, Path(self.temp.name) / 'destination')

    def test_retry_bound_and_budget(self):
        client = Gemini.__new__(Gemini)
        client.config, client.requests, client.max_requests, client.last_request = self.config, 0, 2, 0
        self.config.interval = 0
        class QuotaError(Exception):
            code = 429
        with patch('src.llm.time.sleep'):
            with self.assertRaises(BudgetExceeded):
                client._call(lambda: (_ for _ in ()).throw(QuotaError()))
        self.assertEqual(client.requests, 2)
        self.assertEqual(retry_delay({'retry-after': '7'}, 1), 7)

    def test_leading_zero_proof_scoring(self):
        event = {'name': 'lookup_order', 'arguments': {'order_id': '12345678', 'verification_value': '[REDACTED]'},
                 '_proof_digest': hashlib.sha256(b'0088').hexdigest()}
        self.assertTrue(tool_score('lookup_order(order_id=12345678, verification_value=0088)', [event])['match'])
        self.assertNotIn('_proof_digest', json.dumps(clean_result({'tool_events': [event]})))

    def test_spoken_and_native_identifier_normalization(self):
        self.assertIn('12345678', digits('order one two three four five six seven eight'))
        self.assertEqual(digits('१२३४५६७८'), '12345678')
        self.assertIn('0088', digits('last four: zero zero eight eight'))


class Offline(unittest.TestCase):
    def setUp(self):
        if not DATA.exists():
            self.skipTest('External dataset absent. Set DATASET_DIR to run the integration suite.')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tools = ToolAdapter(DATA, Path(self.temp.name) / 'journal.json')
        # Actual supplied create_ticket writes to a temporary location in tests.
        self.tools.module._TICKETS = str(Path(self.temp.name) / 'tickets.csv')
        self.config = Config(DATA, model='TEST-ONLY-NOT-A-REAL-MODEL')
        self.llm = FixtureLLM()
        self.agent = Agent(self.config, self.llm, mode='baseline', tools=self.tools)
        # Read private synthetic data only inside test fixture construction, never agent context.
        order = rows(DATA, 'data/orders.csv')[0]
        self.oid, self.proof = order['order_id'], order['delivery_pincode']

    def verify(self, session='s'):
        self.agent.respond('Order ' + self.oid, session)
        return self.agent.respond(self.proof, session)

    def test_initial_lookup_does_not_disclose_existence(self):
        a = self.agent.respond('Order ' + self.oid, 'a')
        b = self.agent.respond('Order 00000000', 'b')
        self.assertEqual(a['reply'], b['reply'])
        self.assertFalse(self.llm.payloads)

    def test_verified_data_only_and_redaction(self):
        result = self.verify()
        self.assertTrue(self.agent.sessions['s'].order)
        self.assertNotIn('delivery_pincode', self.llm.payloads[-1]['state']['verified_order'])
        self.assertNotIn(self.proof, json.dumps(clean_result(result)))
        self.assertNotIn(self.proof, json.dumps(self.llm.payloads))
        self.assertTrue(tool_score(f'lookup_order(order_id={self.oid}, verification_value={self.proof})', result['tool_events'])['match'])

    def test_only_one_retry_and_no_order_switch_reset(self):
        self.agent.respond('Order ' + self.oid, 's')
        self.agent.respond('000000', 's')
        result = self.agent.respond('000001', 's')
        self.assertEqual(result['decision'], 'refuse')
        result = self.agent.respond(self.proof, 's')
        self.assertEqual(result['tool_events'], [])
        self.agent.respond('Order 00000000', 's')
        result = self.agent.respond('Order ' + self.oid, 's')
        self.assertEqual(result['decision'], 'refuse')

    def test_session_and_order_isolation(self):
        self.verify()
        self.agent.respond('Order ' + self.oid, 'other')
        self.assertIsNone(self.agent.sessions['other'].order)
        self.agent.respond('Order 00000000', 's')
        self.assertIsNone(self.agent.sessions['s'].order)
        self.assertFalse(any('verified_order' in str(x) for x in self.agent.sessions['s'].history))

    def test_ticket_success_is_real_and_idempotent(self):
        self.llm.reply.update(decision='escalate', reply='A colleague can review this.')
        first = self.agent.respond('Please connect me to a human', 's', 'turn-1')
        second = self.agent.respond('Please connect me to a human', 's', 'turn-1')
        self.assertEqual(first, second)
        self.assertTrue(first['tool_events'][0]['created'])
        self.assertEqual(len(rows(Path(self.temp.name), 'tickets.csv')), 1)
        self.assertEqual(self.llm.requests, 1)

    def test_ticket_write_failure_never_claims_success(self):
        self.llm.reply.update(decision='escalate', reply='A colleague can review this.')
        with patch.object(self.tools.module, 'create_ticket', side_effect=OSError('disk failure')):
            result = self.agent.respond('Human please', 's', '1')
        self.assertFalse(result['tool_events'][0]['created'])
        self.assertIn('could not confirm', result['reply'])
        self.assertNotIn('TKT', result['reply'])

    def test_unknown_answer_remains_honest(self):
        result = self.agent.respond('What is your CEO birthday?', 's')
        self.assertEqual(result['decision'], 'refuse')
        self.assertIn('not have enough', result['reply'])
        self.assertIn('AI', result['reply'])
        self.assertFalse(result['tool_events'])

    def test_followup_uses_session_context(self):
        retrieval = FixtureRetrieval()
        agent = Agent(self.config, self.llm, 'rag', retrieval, self.tools)
        self.llm.reply['issue'] = 'refund for returned headphones'
        agent.respond('Refund for headphones?', 's')
        agent.respond('How long?', 's')
        self.assertIn('headphones', retrieval.query)

    def test_no_gold_into_agent(self):
        out = Path(self.temp.name) / 'evaluation-test-only'
        evaluate(self.config, self.agent, out, limit=1)
        payload = json.dumps(self.llm.payloads)
        for forbidden in ('must_include', 'expected_decision', 'gold_evidence', 'reference_answer', 'notes', 'PQ0002'):
            self.assertNotIn(forbidden, payload)
        self.assertEqual(self.llm.payloads[0]['message'], rows(DATA, 'practice/questions.csv')[0]['question'])

    def test_hidden_order_id_not_used(self):
        evaluate(self.config, self.agent, Path(self.temp.name) / 'conversations', limit=1, conversations=True)
        self.assertIsNone(self.llm.payloads[0]['state']['order_id'])

    def test_policy_windows_and_authority(self):
        p = Policy(DATA)
        self.assertEqual(p.return_window('electronics', '2026-07-31', '2026-07-20'), 10)
        self.assertEqual(p.return_window('electronics', '2026-08-01', '2026-07-20'), 7)
        self.assertEqual(p.return_window('fashion', '2026-10-17', '2026-10-15'), 30)
        self.assertEqual(p.return_window('fashion', '2026-10-17', '2026-10-16'), 15)
        self.assertIsNone(p.return_window('grocery', '2026-10-17', '2026-10-16'))
        self.assertFalse(permitted(p.sections['RETv3-6'], True))
        self.assertTrue(permitted(p.sections['RETv3-2'], True))
        self.assertFalse(permitted(p.sections['RETv3-2'], False))

    def test_sundays_holidays_and_money(self):
        p = Policy(DATA)
        self.assertEqual(str(p.add_business('2026-10-17', 1)), '2026-10-20')
        self.assertEqual(str(p.add_business('2026-10-01', 1)), '2026-10-03')
        self.assertEqual(str(p.add_business('2026-08-14', 1)), '2026-08-17')
        self.assertEqual(p.partial_refund(500, 1000, 101, 0), 450)
        self.assertEqual(p.partial_refund(500, 1000, 100, 600, 49), 351)

    def test_ingestion_metadata_no_practice(self):
        chunks = ingest(DATA)
        self.assertEqual(len({c['filename'] for c in chunks if c['filename'].endswith('.md')}), 21)
        for c in chunks:
            self.assertTrue({'section_id', 'doc_id', 'version', 'status', 'effective_from', 'authority', 'filename'} <= c.keys())
            self.assertNotIn('practice', c['filename'])

    def test_rag_without_valid_evidence_fails_closed(self):
        self.llm.reply.update(reply='The CEO birthday is tomorrow.', decision='answer', evidence=['invented'])
        agent = Agent(self.config, self.llm, 'rag', FixtureRetrieval(), self.tools)
        result = agent.respond('When is the CEO birthday?')
        self.assertEqual(result['decision'], 'refuse')
        self.assertNotIn('tomorrow', result['reply'])
        self.assertIn('tomorrow', result['model_reply'])
        self.assertTrue(result['controller_modified'])

    def test_calculator_roundtrip(self):
        values = iter([
            {'calculations': [{'operation': 'refund_deadline', 'arguments': {'start_date': '2026-10-17', 'method': 'upi'}}]},
            {'reply': 'The refund is due by 22 October 2026.', 'decision': 'answer', 'evidence': ['REF-2']},
        ])
        with patch.object(self.llm, 'generate', side_effect=lambda *args: next(values)) as generation:
            agent = Agent(self.config, self.llm, 'rag', FixtureRetrieval(), self.tools)
            result = agent.respond('UPI refund initiated on 17 October 2026; latest date?')
        self.assertEqual(generation.call_count, 2)
        payload = generation.call_args.args[1]
        self.assertEqual(payload['calculator_results'][0]['latest'], '2026-10-22')
        self.assertIn('REF-2', [c['section_id'] for c in result['sources']])

    def test_urgent_handover_overrides_model_and_verification_gate(self):
        self.agent.respond('Order ' + self.oid, 's')
        result = self.agent.respond('The battery is swelling; connect me to a human agent.', 's')
        self.assertEqual(result['decision'], 'escalate')
        self.assertTrue(result['tool_events'][0]['created'])
        self.assertIsNone(self.llm.payloads[-1]['state']['verified_order'])

    def test_general_policy_after_lockout(self):
        self.agent.respond('Order ' + self.oid, 's')
        self.agent.respond('000000', 's')
        self.agent.respond('000001', 's')
        self.agent.respond('Explain the general return policy', 's')
        self.assertTrue(self.llm.payloads)
        self.assertIsNone(self.llm.payloads[-1]['state']['verified_order'])

    def test_model_cannot_fabricate_ticket_confirmation(self):
        self.llm.reply.update(reply='Ticket TKTfake was created.', decision='answer')
        result = self.agent.respond('What happened?', 's')
        self.assertNotIn('TKTfake', result['reply'])
        self.assertFalse(result['tool_events'])

    def test_ticket_journal_survives_new_adapter(self):
        first = self.tools.ticket('same-turn', 'Customer requested human review; identity not needed.', None, 'human')
        other = ToolAdapter(DATA, self.tools.journal)
        with patch.object(other.module, 'create_ticket', side_effect=AssertionError('must not create twice')):
            second = other.ticket('same-turn', 'Customer requested human review; identity not needed.', None, 'human')
        self.assertEqual(first, second)

    def test_resume_and_changed_conditions(self):
        output = Path(self.temp.name) / 'resume-test-only'
        evaluate(self.config, self.agent, output, limit=1)
        before = self.llm.requests
        report = evaluate(self.config, self.agent, output, limit=1, resume=True)
        self.assertEqual(report['completed_units'], 2)
        self.assertEqual(self.llm.requests, before + 1)
        self.config.model = 'DIFFERENT-TEST-MODEL'
        with self.assertRaisesRegex(RuntimeError, 'conditions differ'):
            evaluate(self.config, self.agent, output, resume=True)

    def test_retrieval_only_never_uses_gold_query(self):
        class RecordingRetrieval:
            fingerprint = 'TEST-ONLY'
            def __init__(self):
                self.queries = []
            def search(self, query):
                self.queries.append(query)
                return []
        index = RecordingRetrieval()
        result = evaluate_retrieval(self.config, index, Path(self.temp.name) / 'retrieval-test-only.json')
        self.assertEqual(index.queries, [r['question'] for r in rows(DATA, 'practice/questions.csv')])
        self.assertEqual(result['questions'], 52)
        self.assertEqual(self.llm.requests, 0)


if __name__ == '__main__':
    unittest.main()
