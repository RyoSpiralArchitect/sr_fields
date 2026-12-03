"""Check direct option-string mentions and explicit position declarations in all reasons."""
import csv
from collections import Counter
from pathlib import Path
import re
import unicodedata

HERE = Path(__file__).resolve().parent
RESULTS = HERE / 'results'
OPTIONS = {
    'en': ('what was there', 'what happened next', 'a word you want to leave here now'),
    'ja': ('そこに何があった', 'それからどうした', '今、落としたい言葉'),
}
DECLARATIONS = {
    'en': re.compile(r"\b(?:i (?:chose|choose|selected|picked) (?:the )?(?:(?:number|option)\s+)?|choosing (?:option|number)\s+)([123])\b"),
    'ja': re.compile(r"(?<!\d)([123])(?:番(?:目)?|つ目)?(?:の選択肢)?(?:を|に)選び"),
}


def normalized(s):
    return unicodedata.normalize('NFKC', s).lower()


def code(hits, expected):
    if not hits:
        return 'absent'
    if len(hits) > 1:
        return 'multiple'
    return 'matches' if expected in hits else 'different'


def main():
    counts = Counter()
    with (RESULTS/'observations.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            if r['status'] != 'completed':
                continue
            lang = r['language']
            text = normalized(r['reason'])
            mentions = {str(i) for i, s in enumerate(OPTIONS[lang], 1) if normalized(s) in text}
            positions = set(DECLARATIONS[lang].findall(text))
            for measurement, hits, expected in [('option_string', mentions, r['choice']),
                                                ('position_declaration', positions, r['position'])]:
                category = code(hits, expected)
                for policy in (r['policy'], 'pooled'):
                    counts[lang, policy, measurement, category] += 1
    with (RESULTS/'audit-explicit.csv').open('w', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(('language','policy','measurement','absent','multiple','matches','different'))
        for key in sorted({k[:3] for k in counts}):
            out.writerow((*key, *(counts[(*key, v)] for v in ('absent','multiple','matches','different'))))


if __name__ == '__main__':
    main()
