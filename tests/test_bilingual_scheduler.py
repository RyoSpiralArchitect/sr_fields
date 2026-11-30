"""Offline regression for an accepted Batch POST whose receipt is lost."""
from contextlib import closing, redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


RUNNER = Path(__file__).resolve().parents[1]/'experimental/dialogue-bilingual/run.py'


class SchedulerTest(unittest.TestCase):
    def test_reserves_capacity_until_lost_receipt_is_reconciled(self):
        with patch.object(sys,'path',sys.path.copy()):
            runner = runpy.run_path(str(RUNNER))
        schedule = runner['run_shards']
        design, batch = runner['design'], runner['batch']
        clock = 0
        submitted = []
        jobs = {}

        with TemporaryDirectory() as directory:
            root = Path(directory)
            shards = {}
            data = b'{"test":true}\n'
            for i in range(1,5):
                folder = root/f'part-{i}'
                folder.mkdir()
                (folder/'requests.jsonl').write_bytes(data)
                design.write_once(folder/'upload.json',{'id':f'file-{i}'})
                shards[folder.name] = dict(input_bytes=len(data),input_sha256=design.sha(data),requests=1)

            def post(method, path, body):
                self.assertEqual((method,path),('POST','batches'))
                request = json.loads(body)
                name = request['metadata']['shard']
                self.assertNotIn(name,[shard for shard,_ in submitted])
                submitted.append((name,clock))
                job_id = f'batch_{len(submitted)}'
                jobs[job_id] = dict(request,id=job_id)
                if name=='part-1':
                    raise TimeoutError('Simulated acceptance followed by a lost response')
                return json.dumps(jobs[job_id])

            def get(path):
                if path=='batches?limit=100':
                    return json.dumps({'data':[{'id':'batch_other'}],'has_more':True})
                if path=='batches?limit=100&after=batch_other':
                    return json.dumps({'data':[jobs['batch_1']] if clock>=2 else [],'has_more':False})
                job_id = path.removeprefix('batches/')
                complete = clock>=2 if job_id in ('batch_1','batch_2') else clock>=3
                state = 'completed' if complete else 'in_progress'
                return json.dumps(dict(jobs[job_id],status=state,request_counts={'completed':int(complete)}))

            def poll_again(_):
                nonlocal clock
                if not clock:
                    with closing(sqlite3.connect(root/'scheduler.sqlite3',timeout=0)) as other:
                        with self.assertRaises(sqlite3.OperationalError):
                            other.execute('BEGIN EXCLUSIVE')
                clock += 1
                self.assertLess(clock,5)

            def collect(state,folder):
                self.assertEqual(state['status'],'completed')
                design.write_once(folder/'collection.json',state)

            with patch.dict(schedule.__globals__,{'get':get}), patch.object(batch,'api',post), \
                 patch.object(batch,'collect',collect), patch.object(runner['time'],'sleep',poll_again), \
                 patch.dict('os.environ',{'OPENAI_API_KEY':'offline-test-key'}), \
                 redirect_stdout(StringIO()),redirect_stderr(StringIO()):
                schedule(root,shards,'offline','start')

            self.assertEqual(submitted,[('part-1',0),('part-2',0),('part-3',2),('part-4',2)])
            self.assertTrue(all((root/name/'collection.json').is_file() for name in shards))
            self.assertEqual(design.read(root/'part-1'/'batch.json')['id'],'batch_1')
