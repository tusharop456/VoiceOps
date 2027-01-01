import unittest
from unittest.mock import Mock
from tests.test_offline import FixtureLLM,FixtureRetrieval
from tests import test_offline as fixtures
from src.agent import Agent
from src.dates import refund_request
from src.response_validation import answer_errors


class RevisedBehavior(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.Offline();self.f.setUp();self.addCleanup(self.f.doCleanups)
    def test_uncertainty_does_not_authorize_ticket_in_either_mode(self):
        for mode in ('baseline','rag'):
            llm=FixtureLLM({'reply':'I need a human','decision':'escalate','evidence':[]})
            agent=Agent(self.f.config,llm,mode,FixtureRetrieval() if mode=='rag' else None,self.f.tools)
            r=agent.respond('Is a student discount available?',mode)
            self.assertFalse(r['tool_events']);self.assertEqual(r['decision'],'clarify')
    def test_natural_hindi_refusal(self):
        llm=FixtureLLM({'reply':'Unsupported made-up answer','decision':'answer','evidence':[]})
        r=Agent(self.f.config,llm,'rag',FixtureRetrieval(),self.f.tools).respond('क्या कोच्चि में दुकान है?')
        self.assertIn('पर्याप्त जानकारी',r['reply']);self.assertNotIn('I do not',r['reply'])
    def test_general_date_input_and_known_refund_validation(self):
        request=refund_request('UPI refund initiated on 17 October 2026; latest date?')
        result=self.f.agent.policy.calculate(request)
        self.assertEqual(result['latest'],'2026-10-22')
        self.assertIsNone(refund_request('Refund initiated in October, date unknown'))
        self.assertIsNone(refund_request('Refund initiated 17 October 2026 or 18 October 2026'))
        facts={'requested_refund_deadline':result}
        self.assertTrue(answer_errors({'decision':'answer','reply':'UPI takes 1 to 3 days'},[],'refund timing',None,facts))
        self.assertFalse(answer_errors({'decision':'answer','reply':'2026-10-20 to 2026-10-22'},[],'refund timing',None,facts))
    def test_baseline_and_rag_share_precomputed_tools(self):
        for mode in ('baseline','rag'):
            llm=FixtureLLM({'reply':'2026-10-22','decision':'answer','evidence':['calculator:policy']})
            r=Agent(self.f.config,llm,mode,FixtureRetrieval() if mode=='rag' else None,self.f.tools).respond('UPI refund initiated on 17 October 2026; latest date?')
            self.assertTrue(llm.payloads[-1]['computed_facts']['requested_refund_deadline'])
            self.assertEqual(r['supporting_evidence'][0]['section_id'],'calculator:policy')
    def test_model_cannot_omit_known_deadline_after_revision(self):
        llm=FixtureLLM({'reply':'Refunds take a few days.','decision':'answer','evidence':['REF-2']})
        r=Agent(self.f.config,llm,'rag',FixtureRetrieval(),self.f.tools).respond('UPI refund initiated on 17 October 2026; latest date?')
        self.assertIn('2026-10-22',r['reply'])
        self.assertEqual(r['supporting_evidence_origin'],'controller')
        self.assertEqual(r['supporting_evidence'][0]['section_id'],'calculator:policy')
        self.assertEqual(r['model_reply'],'Refunds take a few days.')
    def test_public_sku_damage_can_require_review_before_order_lookup(self):
        reasons=self.f.agent.policy.escalation_reasons('SKU ELE-0022 laptop has a crack')
        self.assertIn('high_value_damage',reasons)
    def test_absence_of_policy_is_not_negative_availability(self):
        llm=FixtureLLM({'reply':'We do not offer the requested benefit.','decision':'answer',
            'evidence':[],'answer_supported_by_context':False})
        r=Agent(self.f.config,llm,'baseline',None,self.f.tools).respond('Is there an orbital delivery membership?')
        self.assertNotIn('do not offer',r['reply'])
        self.assertEqual(r['supporting_evidence'],[])
        self.assertEqual(r['tool_events'],[])


class ResponseChecks(unittest.TestCase):
    def test_neighbour_delivery_is_not_missing_parcel_policy(self):
        self.assertTrue(answer_errors({'reply':'We can leave it with your neighbour.'},[],"What if I am not at home?",None,{}))

    def test_shared_year_human_date_range(self):
        from src.dates import dates_in
        self.assertEqual(dates_in('13 अक्टूबर से 15 अक्टूबर 2026'),{'2026-10-13','2026-10-15'})

    def test_citation_schema_has_only_actual_context_ids(self):
        from src.llm import agent_schema
        schema=agent_schema({'mode':'rag','sources':[{'section_id':'REF-2'}]})
        self.assertEqual(schema['properties']['evidence']['items']['enum'],['REF-2'])
        self.assertEqual(agent_schema({'mode':'baseline','sources':[]})['properties']['evidence']['maxItems'],0)
        self.assertIsNone(agent_schema({'message':'connectivity smoke'}))
