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
    r=requests.get("https://api.mercadolibre.com/sites/MLB/search",params={"q":kw,"limit":20},
      headers={"Authorization":f"Bearer {tok}"},timeout=30)
    r.raise_for_status(); out=[]
    for i in r.json().get("results",[]):
        p=i["price"]; o=i.get("original_price") or p; sold=i.get("sold_quantity",0); stock=i.get("available_quantity",99)
        link=i["permalink"]+("&" if "?" in i["permalink"] else "?")+f"matt_tool={E('ML_MATT_TOOL')}&matt_word={E('ML_MATT_WORD')}"
        out.append(dict(id="ML"+i["id"],store="ml",title=i["title"],price=p,old=o,sales=sold,pct=ML_PCT,
          commission=round(p*ML_PCT/100,2),rating=4.5,stock=stock,image=i["thumbnail"].replace("-I.jpg","-O.jpg"),
          link=link,cat=kw,score=score(sold,ML_PCT,4.5,(o-p)/o*100 if o else 0,stock)))
    return out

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
items=sorted(d.values(),key=lambda x:-x["score"])[:200]
if items:  # nunca sobrescreve com lista vazia
    json.dump({"updated":time.strftime("%Y-%m-%d %H:%M:%S"),"items":items},open(OUT,"w"),ensure_ascii=False)
print(len(items),"produtos")
