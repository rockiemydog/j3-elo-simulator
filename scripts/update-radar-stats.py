"""Update only six public J3 per-game statistics; preserve the last valid snapshot."""
import concurrent.futures
import datetime as dt
import importlib.util
import json
import urllib.request
from pathlib import Path

spec = importlib.util.spec_from_file_location('team_stats', Path(__file__).with_name('update-team-stats.py'))
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)
AXES = [('goals', 'score_per_game', 20), ('shots', 'shoot_per_game', 100), ('crosses', 'cross_count_per_game', 100), ('throughPasses', 'through_pass_count_per_game', 100), ('chancesCreated', 'chance_create_per_game', 100), ('aptSeconds', 'apt_pg_rank', 7200)]

def parse(html, key, metric, maximum, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    objects = list(source.flight_objects(html))
    expected = dict(category='j3', year='2026-27', stats=metric, club='all')
    props = next((v for v in objects if v.get('initialParams') == expected and 'rankingList' in v), None)
    if not props:
        raise ValueError('Wrong radar season, league or metric')
    table = next((t for t in props['rankingList'] if t.get('stats', {}).get('value') == metric), None)
    values = []
    for row in (table or {}).get('data', []):
        aliases = dict(zip(source.FULL_NAMES, source.CLUBS.values()))
        name = row.get('club', {}).get('name') or row.get('name') or ''
        club = source.CLUBS.get(row.get('club', {}).get('code')) or aliases.get(source.unicodedata.normalize('NFKC', name).replace(' ', '').replace('\u3000', ''))
        if club is None:
            raise ValueError('Unknown club')
        values.append(dict(club=club, value=source.number(row.get('score'), maximum)))
    if len(values) != 20 or {v['club'] for v in values} != set(source.CLUBS.values()):
        raise ValueError('Incomplete or duplicate clubs')
    text = next((v.get('children') for v in objects if 'updated-date' in v.get('className', '') and isinstance(v.get('children'), str)), '')
    stamp = dt.datetime.strptime(text.removeprefix('更新日: '), '%Y/%m/%d %H:%M').replace(tzinfo=dt.timezone(dt.timedelta(hours=9)))
    if stamp.date() < dt.date(2026, 8, 8) or stamp > now + dt.timedelta(minutes=5):
        raise ValueError('Invalid update date')
    return dict(key=key, metric=metric, kind='average', source=f'https://www.jleague.jp/j3/stats/club/2026-27/{metric}/search-list/', updatedAt=stamp.isoformat(), values=values)

def collect():
    now = dt.datetime.now(dt.timezone.utc)
    def fetch(axis):
        key, metric, maximum = axis
        request = urllib.request.Request(f'https://www.jleague.jp/j3/stats/club/2026-27/{metric}/search-list/', headers={'User-Agent': 'J3-Team-Radar/1.0'})
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read(4_000_001)
        if len(body) > 4_000_000:
            raise ValueError('Oversized radar source')
        return parse(body.decode('utf-8'), key, metric, maximum, now)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        metrics = list(pool.map(fetch, AXES))
    return dict(schemaVersion=1, verified=True, season='2026/27', checkedAt=now.isoformat(), metrics=metrics)

def save(data, path):
    path = Path(path)
    if path.exists():
        old = json.loads(path.read_text())
        for metric in old['metrics']:
            new = next(m for m in data['metrics'] if m['key'] == metric['key'])
            if dt.datetime.fromisoformat(new['updatedAt']) < dt.datetime.fromisoformat(metric['updatedAt']):
                raise ValueError('Regressing radar statistics')
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

if __name__ == '__main__':
    save(collect(), Path(__file__).resolve().parents[1] / 'radar-stats.json')
    print('Validated six public radar statistics for all 20 J3 clubs')
