import datetime as dt
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('radar', ROOT/'scripts/update-radar-stats.py')
radar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar)

class RadarTests(unittest.TestCase):
    def html(self, metric='score_per_game', club_count=20, stamp='2026/12/11 14:17'):
        rows = [dict(club=dict(code=code, name=name), score=1) for code, name in zip(radar.source.CLUBS, radar.source.FULL_NAMES)][:club_count]
        data = dict(initialParams=dict(category='j3', year='2026-27', stats=metric, club='all'), rankingList=[dict(stats=dict(value=metric), data=rows)], date=dict(className='updated-date', children='更新日: '+stamp))
        flight='0:'+json.dumps(data,ensure_ascii=False)+'\n'
        return '<script>self.__next_f.push('+json.dumps([1,flight],ensure_ascii=False)+')</script>'
    def test_exact_scope_and_club_coverage(self):
        self.assertEqual(len(radar.parse(self.html(),'goals','score_per_game',20)['values']),20)
        with self.assertRaises(ValueError):radar.parse(self.html(club_count=19),'goals','score_per_game',20)
        with self.assertRaises(ValueError):radar.parse(self.html(metric='shoot'),'goals','score_per_game',20)
        with self.assertRaises(ValueError):radar.parse(self.html(stamp='2099/01/01 00:00'),'goals','score_per_game',20)
    def test_snapshot_never_regresses(self):
        old=json.loads((ROOT/'radar-stats.json').read_text())
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'radar.json';radar.save(old,path);bad=json.loads(json.dumps(old));bad['metrics'][0]['updatedAt']='2026-08-08T00:00:00+09:00'
            with self.assertRaises(ValueError):radar.save(bad,path)
            self.assertEqual(json.loads(path.read_text()),old)

if __name__=='__main__':unittest.main()
