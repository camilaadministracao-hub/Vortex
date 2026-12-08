import os, json, time, math, hashlib, requests
E=os.getenv
KW=[k.strip() for k in (E("KEYWORDS") or "fone bluetooth,air fryer,smartwatch,organizador cozinha,tenis masculino").split(",")]
ML_PCT=float(E("ML_COMMISSION_PCT","8"))  # estimativa; ajuste conforme a categoria
OUT=E("OUT","docs/products.json")

def score(sales,pct,rating,disc,stock):
    s=min(math.log10(sales+1)/4,1)*40+min(pct/20,1)*25
    s+=max(0,min((rating-3)/2,1))*15+min(disc/50,1)*10+(10 if 0<stock<=10 else 0)
    return round(s)

def ml_token():
    r=requests.post("https://api.mercadolibre.com/oauth/token",data={"grant_type":"client_credentials",
      "client_id":E("ML_CLIENT_ID"),"client_secret":E("ML_CLIENT_SECRET")},timeout=30)
    r.raise_for_status(); return r.json()["access_token"]

def ml(kw,tok):
    # A busca pública do ML (sites/MLB/search) devolve 403 quando chamada de
    # servidores (GitHub Actions e outros IPs de datacenter), mesmo com token.
    # Tentativas, em ordem: 1) Catalog API (products/search + items em lote);
    # 2) busca do site com token; 3) busca do site sem token.
    headers={"Authorization":f"Bearer {tok}","User-Agent":"Vortex/1.0"}
    # 1) Catalog API
    try:
        r=requests.get("https://api.mercadolibre.com/products/search",
            params={"status":"active","site_id":"MLB","q":kw,"limit":20},headers=headers,timeout=30)
        r.raise_for_status()
        ids=[x["id"] for x in r.json().get("results",[])][:20]
        if ids:
            r2=requests.get("https://api.mercadolibre.com/items",
                params={"ids":",".join(ids),"attributes":"id,title,price,original_price,sold_quantity,available_quantity,permalink,thumbnail"},
                headers=headers,timeout=30)
            r2.raise_for_status()
            out=[]
            for wrap in r2.json():
                i=wrap.get("body") or {}
                if wrap.get("code")!=200 or not i: continue
                p=i["price"]; o=i.get("original_price") or p; sold=i.get("sold_quantity",0); stock=i.get("available_quantity",99)
                link=i["permalink"]+("&" if "?" in i["permalink"] else "?")+f"matt_tool={E('ML_MATT_TOOL')}&matt_word={E('ML_MATT_WORD')}"
                out.append(dict(id="ML"+i["id"],store="ml",title=i["title"],price=p,old=o,sales=sold,pct=ML_PCT,
                  commission=round(p*ML_PCT/100,2),rating=4.5,stock=stock,image=i["thumbnail"].replace("-I.jpg","-O.jpg"),
                  link=link,cat=kw,score=score(sold,ML_PCT,4.5,(o-p)/o*100 if o else 0,stock)))
            if out: return out
    except Exception as e: print("ML catalog erro:",e)
    # 2) e 3) busca do site, com e sem token
    for h in (headers,{"User-Agent":"Vortex/1.0"}):
        try:
            r=requests.get("https://api.mercadolibre.com/sites/MLB/search",params={"q":kw,"limit":20},
              headers=h,timeout=30)
            r.raise_for_status(); out=[]
            for i in r.json().get("results",[]):
                p=i["price"]; o=i.get("original_price") or p; sold=i.get("sold_quantity",0); stock=i.get("available_quantity",99)
                link=i["permalink"]+("&" if "?" in i["permalink"] else "?")+f"matt_tool={E('ML_MATT_TOOL')}&matt_word={E('ML_MATT_WORD')}"
                out.append(dict(id="ML"+i["id"],store="ml",title=i["title"],price=p,old=o,sales=sold,pct=ML_PCT,
                  commission=round(p*ML_PCT/100,2),rating=4.5,stock=stock,image=i["thumbnail"].replace("-I.jpg","-O.jpg"),
                  link=link,cat=kw,score=score(sold,ML_PCT,4.5,(o-p)/o*100 if o else 0,stock)))
            return out
        except Exception as e: print("ML busca erro:",e)
    return []

def shopee(kw):
    a,s=E("SHOPEE_APP_ID"),E("SHOPEE_SECRET")
    q='{productOfferV2(keyword:"%s",sortType:2,limit:20){nodes{itemId productName priceMin commissionRate sales ratingStar imageUrl offerLink}}}'%kw.replace('"','')
    body=json.dumps({"query":q},separators=(",",":")); ts=str(int(time.time()))
    sig=hashlib.sha256((a+ts+body+s).encode()).hexdigest()
    r=requests.post("https://open-api.affiliate.shopee.com.br/graphql",data=body,timeout=30,
      headers={"Content-Type":"application/json","Authorization":f"SHA256 Credential={a}, Timestamp={ts}, Signature={sig}"})
    r.raise_for_status(); out=[]
    for n in ((r.json().get("data") or {}).get("productOfferV2") or {}).get("nodes",[]):
        p=float(n["priceMin"]); rate=float(n["commissionRate"]); rt=float(n.get("ratingStar") or 4.5)
        out.append(dict(id="SP"+str(n["itemId"]),store="shopee",title=n["productName"],price=p,old=p,sales=n["sales"],
          pct=round(rate*100,1),commission=round(p*rate,2),rating=rt,stock=99,image=n["imageUrl"],
          link=n["offerLink"],cat=kw,score=score(n["sales"],rate*100,rt,0,99)))
    return out

items=[]
if E("ML_CLIENT_ID"):
    try:
        t=ml_token()
        for k in KW: items+=ml(k,t); time.sleep(1)
    except Exception as e: print("ML erro:",e)
if E("SHOPEE_APP_ID"):
    for k in KW:
        try: items+=shopee(k); time.sleep(1)
        except Exception as e: print("Shopee erro:",e)
d={i["id"]:i for i in items}
items=list(d.values())
# garante no mínimo 6 produtos por palavra-chave, para nenhuma categoria ficar
# vazia só porque os produtos dela têm menos vendas/comissão; o resto completa
# até 200 pelos maiores scores
by_kw={}
for i in items: by_kw.setdefault(i["cat"],[]).append(i)
kept=[]; seen=set()
for v in by_kw.values():
    for i in sorted(v,key=lambda x:-x["score"])[:6]:
        kept.append(i); seen.add(i["id"])
rest=[i for i in sorted(items,key=lambda x:-x["score"]) if i["id"] not in seen]
items=sorted((kept+rest)[:200],key=lambda x:-x["score"])
if items:  # nunca sobrescreve com lista vazia
    json.dump({"updated":time.strftime("%Y-%m-%d %H:%M:%S"),"items":items},open(OUT,"w"),ensure_ascii=False)
print(len(items),"produtos")
