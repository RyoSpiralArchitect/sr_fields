from pathlib import Path
import sys,unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


class Analysis(unittest.TestCase):
    def test_ties_and_sign(self):
        c=a.CONTEXTS[0]
        for d,expected in [(("6","6","7","7"),100),(("7","6","7","6"),-100),
                           (("7","6","6","7"),0)]:
            data={(c,k):d*3 for k in a.SETTINGS}
            rows=[a.rate_vector(data,c,a.SETTINGS)]
            got=a.diagnostics(data,[c],rows)
            self.assertEqual(got["delta"],expected)
            self.assertEqual(got["directional"],int(bool(expected)))
            self.assertEqual(got["bound_high"],expected)
            self.assertEqual(got["bound_low"],expected)

    def test_missing_heart(self):
        c=a.CONTEXTS[0]
        data={(c,k):("6","6","7","7")*3 for k in a.SETTINGS}
        key=c,a.SETTINGS[0]
        data[key]=("",)+data[key][1:]
        self.assertEqual(len(a.complete(data,c)),47)
        self.assertEqual(a.distance_bounds(data,c),(142/144,1))

    def test_averaging(self):
        # Opposing gaps must not cancel before taking absolute values.
        rows=[[0,0,1,0]*3,[1,1,0,0]*3]
        self.assertEqual(a.metric(rows),1)
        self.assertIsNone(a.metric([None]))
