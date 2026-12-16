"""Regression tests for the publication table, independent of the analysis module."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify


class Headlines(unittest.TestCase):
    def setUp(self):
        self.rows = list(verify.table('checks'))
        self.source = {(r['system'], r['line']): r for r in verify.table('correlations')
                       if (r['subset'], r['scope'], r['axis']) == ('full', 'real', 'word')}
        self.raw = {k: float(r['p']) for k, r in self.source.items()}

    def test_baseline_and_changed_columns(self):
        verify.check_headlines(self.rows, self.source, self.raw)
        for column in ('rho', 'p', 'tv_rho', 'early', 'n', 'pairs', 'adjusted', 'stable'):
            rows = [r.copy() for r in self.rows]
            next(r for r in rows if r['line'] == 'ready')[column] = '0.999999'
            with self.subTest(column=column), self.assertRaises(ValueError):
                verify.check_headlines(rows, self.source, self.raw)

    def test_missing_and_duplicate_rows_fail(self):
        for rows in (self.rows[:-1], self.rows[:-1] + [self.rows[0]]):
            with self.assertRaises(ValueError):
                verify.check_headlines(rows, self.source, self.raw)

    def test_corrupt_p_in_both_tables_fails_independent_value(self):
        row = self.rows[1]
        key = row['system'], row['line']
        self.source[key]['p'] = row['p'] = '0.999999'
        with self.assertRaises(ValueError):
            verify.check_headlines(self.rows, self.source, self.raw)


if __name__ == '__main__':
    unittest.main()
