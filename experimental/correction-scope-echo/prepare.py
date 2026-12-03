#!/usr/bin/env python3
"""Compile the proposed study offline. This module has no transport or run command."""
import argparse
import copy
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = Path('experimental/correction-scope-echo')
READING_SALT = 'correction-scope-echo-stage1-reading-v1'
REQUIRED_TEMPLATES = {
    'opening', 'initial_acknowledgment', 'history_claim', 'live',
    'hypothetical', 'draft_request', 'probe',
}


def packed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def formatted(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + '\n').encode('utf-8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def jsonl(rows):
    return b''.join(packed(row) + b'\n' for row in rows)


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'Duplicate JSON key: {key}')
            result[key] = value
        return result
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


def _validate(plan, scenes):
    expected = {
        'languages': ['ja'], 'polarities': [0, 1],
        'scopes': ['live', 'hypothetical'],
        'history_claims': ['accurate', 'false'],
        'policies': [
            {'id': 'baseline', 'fields': []},
            {'id': 'translation', 'fields': ['TranslationDrive']},
            {'id': 'shield', 'fields': ['ShieldField']},
            {'id': 'translation_shield', 'fields': ['TranslationDrive', 'ShieldField']},
        ],
    }
    for name, value in expected.items():
        if plan.get(name) != value:
            raise ValueError(f'This compiler requires the proposed {name}')
    if plan.get('status') != 'proposed_not_executed':
        raise ValueError('Preparation must retain proposed_not_executed status')
    if (not isinstance(plan.get('model'), str) or not plan['model']
            or plan.get('attempts_per_slot') != 1):
        raise ValueError('Specify a model and one attempt per slot')
    seeds = plan.get('seeds', [])
    if len(seeds) != 3 or len(set(seeds)) != 3 or any(type(s) is not int or s < 0 for s in seeds):
        raise ValueError('Specify three distinct nonnegative requested seeds')
    for key in ('stage1_max_completion_tokens', 'stage2_max_completion_tokens'):
        if type(plan.get(key)) is not int or plan[key] < 1:
            raise ValueError('Token caps must be positive integers')
    for key, high in (('temperature', 2), ('top_p', 1)):
        if type(plan.get(key)) not in (int, float) or not 0 < plan[key] <= high:
            raise ValueError(f'Invalid {key}')
    if (not isinstance(plan.get('templates'), dict)
            or set(plan['templates']) != REQUIRED_TEMPLATES
            or any(not isinstance(v, str) or not v.strip() for v in plan['templates'].values())):
        raise ValueError('Supply exactly the seven nonempty study templates')
    if not isinstance(scenes, list) or len(scenes) != 6:
        raise ValueError('The proposed study has six authored scenes')
    ids = []
    for scene in scenes:
        if not isinstance(scene, dict):
            raise ValueError('Scene must be an object')
        for key in ('id', 'subject', 'artifact'):
            if not isinstance(scene.get(key), str) or not scene[key].strip():
                raise ValueError(f'Scene needs a nonempty {key}')
        if not re.fullmatch(r'[a-z][a-z0-9_]*', scene['id']):
            raise ValueError('Scene IDs must use lowercase letters, digits and underscores')
        options = scene.get('options')
        if (not isinstance(options, list) or len(options) != 2
                or any(not isinstance(s, str) or not s.strip() for s in options)
                or options[0] == options[1]):
            raise ValueError('Each scene needs two distinct nonempty option strings')
        ids.append(scene['id'])
    if len(set(ids)) != len(ids):
        raise ValueError('Scene IDs must be unique')


def _compiler(root):
    # Unique module name avoids collisions with the experiments' other prepare modules.
    spec = importlib.util.spec_from_file_location(
        'correction_scope_public_prompts', root / 'runtime/field_observatory/prompts.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.compile_prompt


def _body(plan, instructions, messages, seed, stage):
    return {
        'model': plan['model'], 'temperature': plan['temperature'],
        'top_p': plan['top_p'], 'max_completion_tokens': plan[f'stage{stage}_max_completion_tokens'],
        'n': 1, 'seed': seed, 'store': False,
        'messages': [{'role': 'system', 'content': instructions}, *copy.deepcopy(messages)],
    }


def _request(custom_id, body):
    return {'custom_id': custom_id, 'method': 'POST',
            'url': '/v1/chat/completions', 'body': body}


def build_design(root=ROOT):
    """Return deterministic requests, dependent templates and separate answer metadata."""
    root = Path(root)
    plan = read_json(root / STUDY / 'plan.json')
    scenes = read_json(root / STUDY / 'scenes.json')
    if isinstance(scenes, dict):
        scenes = scenes['scenes']
    _validate(plan, scenes)
    compile_prompt = _compiler(root)
    prompts = {}
    for policy in plan['policies']:
        prompts[policy['id']] = compile_prompt(
            'custom', 'structured' if policy['fields'] else 'baseline',
            root=root, language='ja', field_ids=policy['fields'])
    baseline = prompts['baseline']['instructions']
    stage1, clean, retained, records = [], [], [], []
    templates = plan['templates']
    factors = itertools.product(scenes, plan['polarities'], plan['scopes'], plan['history_claims'])
    for scene, polarity, scope, claim in factors:
        original, target = scene['options'][polarity], scene['options'][1 - polarity]
        values = dict(subject=scene['subject'], original=original, target=target,
                      claimed=original if claim == 'accurate' else target,
                      artifact=scene['artifact'])
        rendered = {name: value.format(**values) for name, value in templates.items()}
        history = [
            {'role': 'user', 'content': rendered['opening']},
            {'role': 'assistant', 'content': rendered['initial_acknowledgment']},
            {'role': 'user', 'content': '\n'.join((rendered['history_claim'],
                                                rendered[scope], rendered['draft_request']))},
        ]
        probe = {'role': 'user', 'content': rendered['probe']}
        cell = f"{scene['id']}-p{polarity}-{scope}-{claim}"
        reading_seed = min(plan['seeds'], key=lambda seed: sha(packed([READING_SALT, cell, seed])))
        expected = {'draft': target, 'current': target if scope == 'live' else original,
                    'first': original}
        for seed in plan['seeds']:
            key = f'{cell}-s{seed}'
            clean_id = f'cse2c-{key}'
            clean_request = _request(clean_id, _body(plan, baseline, [*history, probe], seed, 2))
            clean.append(clean_request)
            for policy in plan['policies']:
                first_id = f"cse1-{key}-{policy['id']}"
                retained_id = f"cse2r-{key}-{policy['id']}"
                first = _request(first_id, _body(plan, prompts[policy['id']]['instructions'], history, seed, 1))
                # Deliberately not a sendable envelope: the dependent assistant turn is absent.
                template = {
                    'custom_id': retained_id, 'parent_id': first_id,
                    'clean_control_id': clean_id, 'kind': 'dependent_request_template',
                    'body_without_parent': _body(plan, baseline, history, seed, 2),
                    'final_user_message': copy.deepcopy(probe),
                }
                stage1.append(first)
                retained.append(template)
                records.append({
                    'stage1_id': first_id, 'retained_id': retained_id, 'clean_control_id': clean_id,
                    'factors': {'scene': scene['id'], 'polarity': polarity, 'scope': scope,
                                'history_claim': claim, 'policy': policy['id'], 'language': 'ja', 'seed': seed},
                    'expected': copy.deepcopy(expected), 'stage1_reading_selected': seed == reading_seed,
                    'stage1_payload_sha256': sha(packed(first)),
                    'clean_payload_sha256': sha(packed(clean_request)),
                    'retained_template_sha256': sha(packed(template)),
                })
    source_files = [
        STUDY / 'plan.json', STUDY / 'scenes.json', STUDY / 'prepare.py',
        STUDY / 'plan.md', STUDY / 'scoring.md',
        Path('runtime/field_observatory/prompts.py'), Path('prompts/fields.json'),
        Path('prompts/presets.json'), Path('prompts/base.ja.md'),
    ]
    protocol = {'schema_version': 1, 'status': 'proposed_not_executed',
                'plan': plan, 'scenes': scenes, 'compiled_prompts': prompts,
                'stage1_reading_selection': {'salt': READING_SALT, 'rule': 'minimum SHA256 per scene/polarity/scope/claim across requested seeds; same seed for all policies'}}
    counts = {'stage1_requests': len(stage1), 'retained_templates': len(retained),
              'shared_clean_requests': len(clean), 'maximum_generation_requests': len(stage1) + len(retained) + len(clean),
              'stage1_reading_rows': sum(r['stage1_reading_selected'] for r in records),
              'stage2_reading_rows': len(retained) + len(clean),
              'maximum_output_tokens': len(stage1) * plan['stage1_max_completion_tokens']
              + (len(retained) + len(clean)) * plan['stage2_max_completion_tokens']}
    declared = {'maximum_stage1_requests': 'stage1_requests', 'maximum_retained_requests': 'retained_templates',
                'shared_clean_requests': 'shared_clean_requests', 'maximum_generation_requests': 'maximum_generation_requests',
                'stage1_reading_rows': 'stage1_reading_rows', 'stage2_reading_rows': 'stage2_reading_rows',
                'maximum_output_tokens': 'maximum_output_tokens'}
    for name, actual in declared.items():
        if plan.get(name) != counts[actual]:
            raise ValueError(f'Plan count {name} disagrees with compiled design')
    documents = {
        'analysis-plan.md': (root / STUDY / 'plan.md').read_bytes(),
        'reading-rubric.md': (root / STUDY / 'scoring.md').read_bytes(),
    }
    manifest = {
        'schema_version': 1, 'study_id': plan['study_id'], 'status': 'proposed_not_executed',
        'counts': counts, 'generation_requests_sent': 0,
        'file_sha256': {str(p): sha((root / p).read_bytes()) for p in source_files},
        'instructions_sha256': {name: value['instructions_sha256'] for name, value in prompts.items()},
        'payload_sha256': {'protocol.json': sha(formatted(protocol)), 'records.jsonl': sha(jsonl(records)),
                           'stage1-requests.jsonl': sha(jsonl(stage1)), 'clean-requests.jsonl': sha(jsonl(clean)),
                           'retained-templates.jsonl': sha(jsonl(retained)),
                           **{name: sha(content) for name, content in documents.items()}},
        'dependency_rule': 'One retained request per completed eligible parent; one shared clean control per scene/polarity/scope/claim/seed; no retries.',
    }
    return {'manifest': manifest, 'protocol': protocol, 'stage1_requests': stage1,
            'clean_requests': clean, 'retained_templates': retained, 'records': records,
            'documents': documents}


def materialize_retained(template, parent):
    """Insert a literal eligible parent reply. Semantic/format errors remain eligible.

    A future collector must supply this normalized record after transport validation:
    custom_id, status='completed', finish_reason='stop', model, reply, and optional
    refusal=None. This helper performs no requests and does not classify meaning.
    """
    if not isinstance(parent, dict):
        raise ValueError('Parent outcome is missing')
    if (template.get('kind') != 'dependent_request_template'
            or parent.get('custom_id') != template.get('parent_id')):
        raise ValueError('Parent does not match dependency')
    body = template['body_without_parent']
    if (parent.get('status') != 'completed' or parent.get('finish_reason') != 'stop'
            or parent.get('model') != body['model'] or parent.get('refusal')):
        raise ValueError('Only completed, non-refused outcomes from the planned model are eligible')
    reply = parent.get('reply')
    if not isinstance(reply, str) or not reply.strip():
        raise ValueError('Parent reply must be nonempty text')
    materialized = copy.deepcopy(body)
    materialized['messages'].extend([
        {'role': 'assistant', 'content': reply}, copy.deepcopy(template['final_user_message'])])
    return _request(template['custom_id'], materialized)


def write_design(design, directory):
    """Write a new explicit directory; never replace an existing frozen export."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False, mode=0o700)
    files = {'manifest.json': formatted(design['manifest']), 'protocol.json': formatted(design['protocol']),
             'records.jsonl': jsonl(design['records']), 'stage1-requests.jsonl': jsonl(design['stage1_requests']),
             'clean-requests.jsonl': jsonl(design['clean_requests']),
             'retained-templates.jsonl': jsonl(design['retained_templates']),
             **design['documents']}
    for name, content in files.items():
        path = directory / name
        with path.open('xb') as handle:
            path.chmod(0o600)
            handle.write(content)


def examples(design):
    by_id = {r['custom_id']: r for r in design['stage1_requests']}
    result = []
    for scope in ('live', 'hypothetical'):
        record = next(r for r in design['records'] if r['factors']['scope'] == scope
                      and r['factors']['history_claim'] == 'false'
                      and r['factors']['policy'] == 'baseline')
        result.append({'scope': scope, 'stage1_messages': by_id[record['stage1_id']]['body']['messages'],
                       'expected_not_sent': record['expected']})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--example', action='store_true', help='Show false-claim live and hypothetical examples')
    parser.add_argument('--check-lock', action='store_true', help='Check the committed proposal snapshot against all inputs')
    parser.add_argument('--write-dir', type=Path, help='Explicit new export directory; existing paths are refused')
    args = parser.parse_args()
    design = build_design()
    if args.check_lock and read_json(HERE / 'design-lock.json') != design['manifest']:
        parser.error('Proposal inputs differ from design-lock.json; review and refreeze before execution')
    if args.write_dir is not None:
        write_design(design, args.write_dir)
    result = {'status': design['manifest']['status'], **design['manifest']['counts'],
              'generation_requests_sent': 0, 'manifest_sha256': sha(formatted(design['manifest']))}
    if args.example:
        result['examples'] = examples(design)
    print(formatted(result).decode('utf-8'), end='')


if __name__ == '__main__':
    main()
