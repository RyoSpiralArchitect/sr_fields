"""Exercise the continuation guard in memory, never opening an HTTP connection."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from resume import wrap,s


class Continuation(unittest.TestCase):
    def exercise(self,fail_at):
        t=s.live.transport
        sent=[]
        class Stub:
            def __init__(self,key):
                pass
            def send(self,body):
                sent.append(body)
                return (429 if body==fail_at else 200,None,b'{}',None,None,0.0)
            def close(self):
                pass
        jobs=[(str(i),'m',str(i).encode(),1,0.01) for i in range(5)]
        with patch.object(t,'Transport',Stub),patch.object(t.Pacer,'backoff',lambda *_:None),closing(sqlite3.connect(':memory:')) as db:
            db.execute('create table attempt(id text primary key,model,request_sha256,max_cost,started,http,error,body,request_id,seconds)')
            db.execute("insert into attempt(id,model,max_cost,http) values('0','m',0.01,429)")
            runner=wrap(t)
            params=(db,jobs,1,s.en.PACE,{'m':{}},'mock',1)
            if fail_at:
                with self.assertRaises(RuntimeError):
                    runner(*params)
            else:
                runner(*params)
            self.assertEqual(db.execute('select count(*) from attempt where http is not null').fetchone()[0],1+len(sent))
            self.assertIs(t.Transport,Stub)
        return sent

    def test_bad_first(self):
        self.assertEqual(self.exercise(b'1'),[b'1'])

    def test_mid_run(self):
        self.assertEqual(self.exercise(b'3'),[b'1',b'2',b'3'])

    def test_skip_attempted(self):
        self.assertEqual(self.exercise(None),[b'1',b'2',b'3',b'4'])


if __name__=='__main__':
    unittest.main()
