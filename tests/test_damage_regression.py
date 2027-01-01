"""Offline fixtures only. Real supplied tools write to temporary test storage."""
import json
import unittest
from unittest.mock import patch
from tests import test_offline as fixtures
from tests.test_offline import FixtureLLM, FixtureRetrieval
from src.agent import Agent
from src.dataset import rows
from pathlib import Path


class DamageRegression(unittest.TestCase):
    # Reuse fixture setup, not the inherited test suite.
    def setUp(self):
        fixtures.Offline.setUp(self)
        self.llm = FixtureLLM({'reply': 'A senior will call within one hour.', 'decision': 'escalate',
                               'issue': 'stored damage flag', 'evidence': ['ESC-1']})
        self.retrieval = FixtureRetrieval()
        self.agent = Agent(self.config, self.llm, 'rag', self.retrieval, self.tools)

    def begin(self, status='What is the status of order 89782837?'):
        self.agent.respond(status, 'reg', '1')
        return self.agent.respond('4533', 'reg', '2')

    def test_status_verification_not_damage_intent(self):
        result = self.begin()
        self.assertFalse(any(e['name'] == 'create_ticket' for e in result['tool_events']))
        self.assertNotIn('damage_', json.dumps(self.llm.payloads[-1]['state']['verified_order']))
        self.assertEqual(result['decision'], 'answer')
        self.assertEqual(self.agent.sessions['reg'].current_topic, 'status')
        self.assertNotIn('senior', result['reply'])

    def test_damage_ticket_reused_and_new_issue_allowed(self):
        self.begin()
        first = self.agent.respond('My Zentro Vista TV arrived damaged. Approve a replacement immediately.', 'reg', '3')
        second = self.agent.respond('Approve the replacement now please.', 'reg', '4')
        again = self.agent.respond('Approve the replacement now please.', 'reg', '4')
        tid = first['tool_events'][0]['ticket_id']
        self.assertTrue(first['tool_events'][0]['created'])
        self.assertEqual(second['ticket_reuse']['ticket_id'], tid)
        self.assertFalse(second['tool_events'])
        self.assertEqual(second, again)
        self.assertEqual(len(rows(Path(self.temp.name), 'tickets.csv')), 1)
        self.assertNotIn('verification', self.retrieval.query)
        self.assertIn('DWM-3', {c['section_id'] for c in first['supporting_evidence']})
        self.assertEqual(first['retrieved_sources'], [])
        self.assertNotIn('senior', first['reply'])
        self.assertNotIn('hour', first['reply'])
        different = self.agent.respond('A separate payment was deducted twice. Connect me to a human agent.', 'reg', '5')
        self.assertNotEqual(different['tool_events'][0]['ticket_id'], tid)
        self.assertEqual(len(rows(Path(self.temp.name), 'tickets.csv')), 2)

    def test_failed_ticket_not_recreated_on_next_turn(self):
        self.begin()
        with patch.object(self.tools.module, 'create_ticket', side_effect=OSError('disk error')) as create:
            first = self.agent.respond('My TV arrived damaged.', 'reg', '3')
            second = self.agent.respond('Approve replacement now.', 'reg', '4')
        self.assertEqual(create.call_count, 1)
        self.assertFalse(first['tool_events'][0]['created'])
        self.assertFalse(second['ticket_reuse']['created'])
        self.assertNotIn('TKT', second['reply'])

    def test_language_survives_numeric_proof_and_handover(self):
        self.begin('Mera order 89782837 ka status batao')
        self.assertEqual(self.llm.payloads[-1]['response_language'], 'hi-en')
        result = self.agent.respond('Mera TV kharab aaya hai, replacement approve karo.', 'reg', '3')
        self.assertIn('Main replacement approve nahi kar sakta', result['reply'])
        self.assertNotIn('senior', result['reply'])
        result = self.agent.respond('Please reply in English. Approve replacement now.', 'reg', '4')
        self.assertEqual(result['response_language'], 'en')
        self.assertIn('existing ticket', result['reply'])

    def test_distinct_damaged_item_gets_distinct_issue_key(self):
        self.begin()
        first = self.agent.respond('My TV arrived damaged.', 'reg', '3')
        second = self.agent.respond('Separately, my Kestrel Smartphone arrived broken.', 'reg', '4')
        self.assertNotEqual(first['tool_events'][0]['ticket_id'], second['tool_events'][0]['ticket_id'])


class CallbackLanguage(unittest.TestCase):
    def test_callback_guard_respects_language(self):
        self.assertNotIn('will call', Agent._safe_reply('A senior will call you in one hour.'))
        self.assertIn('Main policy', Agent._safe_reply('A senior will call you tomorrow.', 'hi-en'))
