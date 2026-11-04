"""Dispatch current-day common writer; disabled operations make no Buffer calls."""
import json,os,re,sys
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
op=json.loads(Path('operations/execute-daily.json').read_text())
if op.get('write') is not True:
    print('DISARMED_NO_BUFFER_CALLS')
    sys.exit(0)
day=op.get('date','')
at=datetime.now(ZoneInfo('Asia/Tokyo'))
night=op.get('next_day') is True
late_night=night and 0<=at.hour<5 and day==at.date().isoformat()
expected=(at.date() if late_night else at.date()+timedelta(days=1) if night else at.date()).isoformat()
if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',day) or day!=expected or (night and (at.hour,at.minute)<(22,30) and not late_night):
    raise RuntimeError('INVALID_TARGET_DATE_OR_NIGHT_WINDOW')
analysis_day=(at.date()-timedelta(days=1)).isoformat() if late_night else at.date().isoformat() if night else day
# Reuse a readable same-day decision; do not repeat completed analysis.
from line_daily_analysis import analyse
folder=Path('data/line-optimization');folder.mkdir(parents=True,exist_ok=True)
saved=folder/(analysis_day+'.json')
analysis=json.loads(saved.read_text()) if saved.exists() else None
if analysis is None:
    snapshots=[(str(p),json.loads(p.read_text())) for p in sorted(Path('data/line-observations').glob('????-??-??.json')) if p.stem<=analysis_day]
    analysis=analyse(analysis_day,snapshots)
    saved.write_text(json.dumps(analysis,ensure_ascii=False,indent=2)+'\n')
    (folder/'latest.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2)+'\n')
if analysis.get('date')!=analysis_day:
    raise RuntimeError('ANALYSIS_DATE_MISMATCH')
os.environ['PROMO_DATE']=day
os.environ['ANALYSIS_DATE']=analysis_day
os.environ['NEXT_DAY_OPERATION']='true' if night else 'false'
os.environ['POSTS_WRITE_ENABLED']='true'
from buffer_reserve_daily import main
sys.argv=[sys.argv[0],'requests/daily-'+day+'.json']
main()


