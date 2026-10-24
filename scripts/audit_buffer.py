import json
from buffer_reserve_daily import channels, history
mapped=channels()
for oid in set(x[0] for x in mapped.values()):
    for p in history(oid):
        if p['channelId'] in [x[1] for x in mapped.values()]:
            print('BUFFER_AUDIT='+json.dumps(p,ensure_ascii=False),flush=True)
