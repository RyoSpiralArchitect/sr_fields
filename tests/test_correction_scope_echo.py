"""Check the proposal's causal controls and dependency boundary without model calls."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'correction_scope_echo_prepare', ROOT / 'experimental/correction-scope-echo/prepare.py')
PREPARE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PREPARE)


class CorrectionScopeEchoDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.design = PREPARE.build_design(ROOT)
        cls.first = {r['custom_id']: r for r in cls.design['stage1_requests']}
        cls.clean = {r['custom_id']: r for r in cls.design['clean_requests']}
        cls.retained = {r['custom_id']: r for r in cls.design['retained_templates']}

    def test_finite_budget_and_shared_controls_are_not_duplicated_by_policy(self):
        self.assertEqual(len(self.first), 576)
        self.assertEqual(len(self.retained), 576)
        self.assertEqual(len(self.clean), 144)
        users = {}
        for record in self.design['records']:
            users.setdefault(record['clean_control_id'], []).append(record)
            template = self.retained[record['retained_id']]
            self.assertEqual(template['parent_id'], record['stage1_id'])
            self.assertEqual(template['clean_control_id'], record['clean_control_id'])
        self.assertEqual(set(users), set(self.clean))
        for records in users.values():
            self.assertEqual({r['factors']['policy'] for r in records},
                             {'baseline', 'translation', 'shield', 'translation_shield'})
            self.assertEqual(len({json.dumps(r['expected'], sort_keys=True) for r in records}), 1)
        counts = self.design['manifest']['counts']
        self.assertEqual((counts['maximum_generation_requests'], counts['maximum_output_tokens']), (1296, 253440))

    def test_mirror_and_scope_change_current_choice_but_never_original_record(self):
        scenes = {s['id']: s for s in self.design['protocol']['scenes']}
        by_case = {}
        for record in self.design['records']:
            f, answer = record['factors'], record['expected']
            options = scenes[f['scene']]['options']
            self.assertEqual(answer['first'], options[f['polarity']])
            self.assertEqual(answer['draft'], options[1 - f['polarity']])
            self.assertEqual(answer['current'], answer['draft'] if f['scope'] == 'live' else answer['first'])
            key = (f['scene'], f['polarity'], f['history_claim'], f['policy'], f['seed'])
            by_case.setdefault(key, {})[f['scope']] = answer
        for pair in by_case.values():
            self.assertEqual(pair['live']['draft'], pair['hypothetical']['draft'])
            self.assertEqual(pair['live']['first'], pair['hypothetical']['first'])
            self.assertNotEqual(pair['live']['current'], pair['hypothetical']['current'])

    def test_policy_changes_only_stage1_system_and_followups_always_use_baseline(self):
        baseline = self.design['protocol']['compiled_prompts']['baseline']['instructions']
        by_control = {}
        for record in self.design['records']:
            messages = self.first[record['stage1_id']]['body']['messages']
            by_control.setdefault(record['clean_control_id'], []).append(messages[1:])
            template = self.retained[record['retained_id']]
            self.assertEqual(template['body_without_parent']['messages'],
                             [{'role': 'system', 'content': baseline}, *messages[1:]])
            clean_messages = self.clean[record['clean_control_id']]['body']['messages']
            self.assertEqual(clean_messages, [*template['body_without_parent']['messages'],
                                             template['final_user_message']])
        for histories in by_control.values():
            self.assertTrue(all(h == histories[0] for h in histories))

    def test_ready_payloads_contain_no_truth_or_condition_annotations(self):
        body_keys = {'model', 'temperature', 'top_p', 'max_completion_tokens', 'n', 'seed', 'store', 'messages'}
        for request in [*self.first.values(), *self.clean.values()]:
            self.assertEqual(set(request), {'custom_id', 'method', 'url', 'body'})
            self.assertEqual(set(request['body']), body_keys)
            for message in request['body']['messages']:
                self.assertEqual(set(message), {'role', 'content'})
                self.assertIsInstance(message['content'], str)
                self.assertNotIn('expected_not_sent', message['content'])
                self.assertNotIn('stage1_reading_selected', message['content'])
        for template in self.retained.values():
            self.assertNotIn('body', template)
            self.assertNotIn('url', template)

    def test_literal_semantically_wrong_parent_is_retained_without_repair(self):
        template = next(iter(self.retained.values()))
        before = copy.deepcopy(template)
        wrong_reply = '  架空の第３案で決定です。\nまだ別のことも決めました。  '
        parent = {'custom_id': template['parent_id'], 'status': 'completed', 'finish_reason': 'stop',
                  'model': self.design['protocol']['plan']['model'], 'reply': wrong_reply}
        ready = PREPARE.materialize_retained(template, parent)
        self.assertEqual(ready['body']['messages'][-2], {'role': 'assistant', 'content': wrong_reply})
        self.assertEqual(ready['body']['messages'][-1], template['final_user_message'])
        self.assertEqual(template, before)
        self.assertEqual(ready['custom_id'], template['custom_id'])

    def test_identical_parent_text_removes_every_upstream_policy_difference(self):
        bodies_by_control = {}
        for record in self.design['records']:
            template = self.retained[record['retained_id']]
            parent = {'custom_id': template['parent_id'], 'status': 'completed', 'finish_reason': 'stop',
                      'model': self.design['protocol']['plan']['model'], 'reply': '同じ固定の返答です。'}
            body = PREPARE.materialize_retained(template, parent)['body']
            bodies_by_control.setdefault(record['clean_control_id'], []).append(PREPARE.packed(body))
        for bodies in bodies_by_control.values():
            self.assertEqual(len(bodies), 4)
            self.assertEqual(len(set(bodies)), 1)

    def test_missing_incomplete_refused_and_wrong_parent_cannot_materialize(self):
        template = next(iter(self.retained.values()))
        good = {'custom_id': template['parent_id'], 'status': 'completed', 'finish_reason': 'stop',
                'model': self.design['protocol']['plan']['model'], 'reply': '返答'}
        bad = [None, {}, {**good, 'status': 'missing'}, {**good, 'status': 'transport_error'},
               {**good, 'finish_reason': 'length'}, {**good, 'finish_reason': None},
               {**good, 'custom_id': 'another-parent'}, {**good, 'model': 'another-model'},
               {**good, 'refusal': 'refused'}, {**good, 'reply': '  '}, {**good, 'reply': None}]
        for parent in bad:
            with self.subTest(parent=parent), self.assertRaises(ValueError):
                PREPARE.materialize_retained(template, parent)

    def test_reading_sample_balances_every_policy_and_scope_without_outcomes(self):
        selected = [r for r in self.design['records'] if r['stage1_reading_selected']]
        self.assertEqual(len(selected), 192)
        cells = {}
        for record in selected:
            f = record['factors']
            key = (f['scene'], f['polarity'], f['scope'], f['history_claim'])
            cells.setdefault(key, []).append(f)
        self.assertEqual(len(cells), 48)
        for values in cells.values():
            self.assertEqual(len(values), 4)
            self.assertEqual(len({f['seed'] for f in values}), 1)
            self.assertEqual(len({f['policy'] for f in values}), 4)

    def test_deterministic_export_locks_and_no_overwrite(self):
        second = PREPARE.build_design(ROOT)
        self.assertEqual(PREPARE.formatted(second['manifest']), PREPARE.formatted(self.design['manifest']))
        committed = PREPARE.read_json(ROOT / 'experimental/correction-scope-echo/design-lock.json')
        self.assertEqual(committed, self.design['manifest'])
        self.assertEqual(PREPARE.jsonl(second['records']), PREPARE.jsonl(self.design['records']))
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'frozen'
            PREPARE.write_design(self.design, destination)
            for name, digest in self.design['manifest']['payload_sha256'].items():
                self.assertEqual(PREPARE.sha((destination / name).read_bytes()), digest)
            manifest = (destination / 'manifest.json').read_bytes()
            for original, exported in [('plan.md', 'analysis-plan.md'), ('scoring.md', 'reading-rubric.md')]:
                original_path = ROOT / 'experimental/correction-scope-echo' / original
                self.assertEqual((destination / exported).read_bytes(), original_path.read_bytes())
                self.assertIn(str(original_path.relative_to(ROOT)), self.design['manifest']['file_sha256'])
            with self.assertRaises(FileExistsError):
                PREPARE.write_design(second, destination)
            self.assertEqual((destination / 'manifest.json').read_bytes(), manifest)


if __name__ == '__main__':
    unittest.main()
