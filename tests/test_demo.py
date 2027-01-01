"""Public fixture checks independent of the historical dataset."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

import run
from src.config import ROOT
from src.tool_adapter import ToolAdapter


class PublicDemo(unittest.TestCase):
    def test_unknown_wrong_and_missing_proof_are_indistinguishable(self):
        tools = ToolAdapter(ROOT / 'demo')
        for order, proof in [('00000000', '0042'), ('90000001', '7310'),
                             ('90000001', None), ('90000001', '42')]:
            with self.subTest(order=order, proof=proof):
                self.assertEqual(tools.lookup(order, proof), {'verified': False})

    def test_adapter_filters_private_fields_and_keeps_orders_separate(self):
        tools = ToolAdapter(ROOT / 'demo')
        self.assertEqual(tools.lookup('90000001', '0042'), {
            'verified': True, 'product': 'Cloudberry mug', 'status': 'shipped'})
        self.assertEqual(tools.lookup('90000002', '7310'), {
            'verified': True, 'product': 'Moonleaf notebook', 'status': 'processing'})

    def test_missing_dataset_stops_before_speech_setup(self):
        errors = StringIO()
        with patch('sys.argv', ['run.py', 'speech-smoke']), \
                patch('run.Config.load', return_value=run.Config(ROOT / 'demo' / 'absent')), \
                redirect_stderr(errors), self.assertRaises(SystemExit) as exit_code:
            run.main()
        self.assertEqual(exit_code.exception.code, 2)
        self.assertIn('DATASET_DIR', errors.getvalue())
        self.assertIn('run.py demo', errors.getvalue())

    def test_cli_skips_provider_configuration_and_network(self):
        output = StringIO()
        with patch('sys.argv', ['run.py', 'demo', '--proof', '0042']), \
                patch('run.Config.load', side_effect=AssertionError), \
                patch('socket.socket.connect', side_effect=AssertionError), redirect_stdout(output):
            self.assertEqual(run.main(), 0)
        self.assertEqual(json.loads(output.getvalue()), {
            'synthetic': True, 'verified': True, 'product': 'Cloudberry mug', 'status': 'shipped'})
