"""Dispatch current-day common writer; disabled operations make no Buffer calls."""
import json,os,re,sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
op=json.loads(Path('operations/execute-daily.json').read_text())
if op.get('write') is not True:
    print('DISARMED_NO_BUFFER_CALLS')
    sys.exit(0)
day=op.get('date','')
if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',day) or day!=datetime.now(ZoneInfo('Asia/Tokyo')).date().isoformat():
    raise RuntimeError('CURRENT_JST_DAY_REQUIRED')
# Offline analysis uses only saved observations; missing sources keep baseline.
from line_daily_analysis import analyse
snapshots=[(str(p),json.loads(p.read_text())) for p in sorted(Path('data/line-observations').glob('????-??-??.json')) if p.stem<=day]
analysis=analyse(day,snapshots)
folder=Path('data/line-optimization');folder.mkdir(parents=True,exist_ok=True)
(folder/(day+'.json')).write_text(json.dumps(analysis,ensure_ascii=False,indent=2)+'\\n')
(folder/'latest.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2)+'\\n')
os.environ['PROMO_DATE']=day
os.environ['POSTS_WRITE_ENABLED']='true'
from buffer_reserve_daily import main
sys.argv=[sys.argv[0],'requests/daily-'+day+'.json']
main()
