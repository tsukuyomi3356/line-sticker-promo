import json,sys
from pathlib import Path
from datetime import timedelta
from buffer_reserve_daily import channels,history,gql,remote_journal,persist,check,stamp,now

def same_media(a,b):
    return a["channelId"]==b["channelId"] and stamp(a["dueAt"])==stamp(b["dueAt"]) and a["assets"]==b["assets"] and b["status"]=="scheduled"
def main():
    req=json.loads(Path("requests/text-revisions-2026-10-21.json").read_text())
    check(req["date"]==str(now().date()),"Wrong date")
    check(len(req["edits"])==20 and len({e["post_id"] for e in req["edits"]})==20,"Invalid edit set")
    for e in req["edits"]:
        check(len(e["new_text"])<= (140 if e["service"]=="x" else 500),"Text too long")
        check("https://line.me/S/sticker/"+e["sticker_id"] in e["new_text"],"Missing URL")
    mapped=channels()
    j,_=remote_journal()
    verified=0;skipped=0
    for e in req["edits"]:
        oid,cid=mapped[e["service"]]
        found=[p for p in history(oid) if p["id"]==e["post_id"]]
        check(len(found)==1,"Post missing")
        p=found[0]
        check(p["channelId"]==cid and stamp(p["dueAt"])==stamp(e["scheduled_at"]),"Post identity mismatch")
        record=next(r for r in j["posts"] if r["post_id"]==e["post_id"])
        if p["status"]!="scheduled" or stamp(p["dueAt"])<=now()+timedelta(seconds=45):
            record["text_edit_state"]="skipped_already_published_or_imminent";persist(j);skipped+=1;continue
        check(len(p["assets"])==1 and p["assets"][0]["id"] in record["asset_ids"],"Image changed")
        if p["text"]!=e["new_text"]:
            check(p["text"]==e["old_text"],"Unexpected concurrent text change")
            check(record.get("text_edit_state")!="要照合","Prior unknown outcome; inspect before retry")
            record["text_edit_state"]="準備中"
            record["text_before_edit"]=e["old_text"]
            record["text_edit_target"]=e["new_text"]
            persist(j)
            q='mutation {editPost(input:{id:'+json.dumps(e["post_id"])+',text:'+json.dumps(e["new_text"],ensure_ascii=False)+'}) {... on PostActionSuccess {post {id}} ... on MutationError {message}}}'
            try:
                result=gql(q)["editPost"]
                check(result.get("post",{}).get("id")==e["post_id"],"Edit rejected")
                after=[x for x in history(oid) if x["id"]==e["post_id"]]
                check(len(after)==1 and after[0]["text"]==e["new_text"] and same_media(p,after[0]),"Edit readback mismatch")
            except Exception:
                record["text_edit_state"]="要照合";persist(j);raise
        record.update(text=e["new_text"],text_edit_state="変更成功",text_character_count=len(e["new_text"]),text_edit_verified_at=now().isoformat())
        persist(j);verified+=1
        print("TEXT_EDIT_VERIFIED="+json.dumps({"id":e["post_id"],"service":e["service"],"sticker_id":e["sticker_id"],"characters":len(e["new_text"])},ensure_ascii=False),flush=True)
    # Complete final readback covers all post IDs, media and times again.
    final=[]
    for oid in set(o for o,c in mapped.values()):final.extend(history(oid))
    for e in req["edits"]:
        r=next(r for r in j["posts"] if r["post_id"]==e["post_id"])
        if r.get("text_edit_state")!="変更成功":continue
        p=next(p for p in final if p["id"]==e["post_id"])
        check(p["text"]==e["new_text"] and stamp(p["dueAt"])==stamp(e["scheduled_at"]) and [a["id"] for a in p["assets"]]==r["asset_ids"],"Final verification mismatch")
    print("FINAL_TEXT_UPDATES="+str(verified)+" SKIPPED="+str(skipped),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:print("STOPPED_SAFE: "+str(e)[:200],flush=True);sys.exit(1)
