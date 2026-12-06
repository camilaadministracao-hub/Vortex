import os, json, time, random, sqlite3, requests, datetime as dt
from zoneinfo import ZoneInfo
TZ=ZoneInfo("America/Sao_Paulo"); C=json.load(open(os.getenv("CONFIG","config.json")))
SENDER=os.getenv("SENDER_URL","http://sender:3000"); H={"x-token":os.getenv("SENDER_TOKEN","")}
DRY=os.getenv("DRY_RUN","1")=="1"; URL=os.getenv("PRODUCTS_URL","")
db=sqlite3.connect("data/vortex.db"); db.execute("create table if not exists sends(id integer primary key,pid,grp,ts real,status,err)"); db.commit()

def load():
    r=requests.get(URL,timeout=30); r.raise_for_status(); return r.json()["items"]
def text(p): return f"🔥 {p['title'][:80]}\n💰 R$ {p['price']:.2f}\n👉 {p['link']}"
def ok_to_send(pid,g):
    now=time.time()
    if db.execute("select 1 from sends where pid=? and grp=? and status='ok' and ts>?",(pid,g,now-C["cooldown_hours"]*3600)).fetchone(): return False
    d0=dt.datetime.now(TZ).replace(hour=0,minute=0,second=0).timestamp()
    n=db.execute("select count(*) from sends where grp=? and status='ok' and ts>?",(g,d0)).fetchone()[0]
    return n<C["daily_limit"]
def send(g,p):
    err=""
    for a in range(3):
        try:
            if DRY: print("[DRY]",g,p["title"][:50]); return log(p,g,"ok","dry")
            r=requests.post(SENDER+"/send",headers=H,json={"jid":g,"text":text(p),"image":p.get("image")},timeout=60)
            if r.ok: return log(p,g,"ok","")
            err=r.text
        except Exception as e: err=str(e)
        time.sleep(10*(a+1))
    log(p,g,"falha",err)
def log(p,g,st,err):
    db.execute("insert into sends(pid,grp,ts,status,err) values(?,?,?,?,?)",(p["id"],g,time.time(),st,err)); db.commit()
def slot():
    items=[p for p in load() if p["score"]>=C["min_score"] and (not C.get("stores") or p["store"] in C["stores"])]
    for g in C["groups"]:
        n=0
        for p in items:
            if n>=C["per_slot"]: break
            if not ok_to_send(p["id"],g): continue
            send(g,p); n+=1; time.sleep(random.uniform(*C["jitter"]))
done=set()
print("worker ativo | DRY_RUN =",DRY)
while True:
    now=dt.datetime.now(TZ); key=(now.date(),now.strftime("%H:%M"))
    if now.weekday() in C["days"] and now.strftime("%H:%M") in C["times"] and key not in done:
        done.add(key)
        try: slot()
        except Exception as e: print("erro slot:",e)
    time.sleep(20)
