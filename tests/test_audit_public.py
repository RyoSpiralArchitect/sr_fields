from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_public import PATTERNS


class AuditPublicTests(unittest.TestCase):
    def test_credential_pattern_handles_ordinary_experiment_ids(self):
        pattern = PATTERNS['credential-like token']
        self.assertIsNone(pattern.search('desk-lamp-uen-fja-mfff-s12049-mini-t1-blocked-a0b1'))
        legacy = 'sk-' + 'x' * 24
        project = 'sk-proj-' + 'x' * 24
        self.assertIsNotNone(pattern.search(legacy))
        self.assertIsNotNone(pattern.search(f'OPENAI_API_KEY="{legacy}"'))
        self.assertIsNotNone(pattern.search('literal-prefix' + project))
