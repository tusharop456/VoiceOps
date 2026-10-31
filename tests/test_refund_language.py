import unittest
from unittest.mock import Mock
from src.response_validation import refund_errors
from src.speech import speech_text


class RefundLanguage(unittest.TestCase):
    def test_agent_revises_missing_qualifiers_from_same_context(self):
        from tests.test_offline import Offline, FixtureLLM
        from src.agent import Agent
        from src.config import Config
        fixture=Offline();fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        llm=FixtureLLM()
        corrected='रिफंड शुरू होने के बाद UPI में 1 से 3 कामकाजी दिन लगते हैं।'
        llm.generate=Mock(side_effect=[
            {'reply':'UPI में 1 से 3 दिन लगते हैं।','decision':'answer','evidence':['REF-2']},
            {'reply':corrected,'decision':'answer','evidence':['REF-2']}])
        source=fixture.agent.policy.sections['REF-2']
        retrieval=Mock();retrieval.search.return_value=[source]
        agent=Agent(fixture.config,llm,'rag',retrieval,fixture.tools)
        result=agent.respond('रिफंड आने में कितना समय लगता है?', 'refund-regression')
        self.assertIn(corrected,result['reply'])
        self.assertIn('AI सहायक',result['reply'])
        self.assertEqual(llm.generate.call_count,2)
        self.assertEqual(result['supporting_evidence'],[source])
        self.assertEqual(result['tool_events'],[])

    def test_qualifiers_in_three_languages_and_speech(self):
        replies = [
            'After refund initiation, UPI takes 1 to 3 business days and cards 5 to 7 business days.',
            'रिफंड शुरू होने के बाद UPI में 1 से 3 कामकाजी दिन और कार्ड में 5 से 7 कामकाजी दिन लगते हैं।',
            'Refund shuru hone ke baad UPI 1 se 3 business days aur card 5 se 7 business days leta hai.',
        ]
        for reply in replies:
            self.assertFalse(refund_errors({'reply':reply},[{'section_id':'REF-2'}],'refund timing'))
            self.assertEqual(speech_text(reply),reply)
        for reply in ('UPI 1 to 3 days; card 5 to 7 days.', 'UPI में 1 से 3 दिन और कार्ड में 5 से 7 दिन लगते हैं।', 'UPI 1 se 3 din, card 5 se 7 din.'):
            self.assertEqual(len(refund_errors({'reply':reply},[{'section_id':'REF-2'}],'refund timing')),2)

    def test_general_question_and_context_boundary(self):
        src=[{'section_id':'REF-2'}]
        self.assertTrue(refund_errors({'reply':'Which order and item is the refund for?'},src,'When will a refund arrive?'))
        self.assertFalse(refund_errors({'reply':'Which payment method did you use?'},src,'When will a refund arrive?'))
        self.assertFalse(refund_errors({'reply':'Which order?'},src,'Where is my specific refund?','12345678'))
        self.assertFalse(refund_errors({'reply':'UPI takes 3 days'},[],'refund timing'))
        self.assertFalse(refund_errors({'reply':'After refund initiation Wallet takes 2 hours.'},src,'Wallet refund timing'))
