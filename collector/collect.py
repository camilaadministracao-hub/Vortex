import os, json, time, math, hashlib, requests
E=os.getenv
# Mineração IA: termos por nicho, revisados por temporada (28/12/2026,
# virada para janeiro: organização, verão, volta às aulas, projeto verão).
# O Vórtex atende TODOS os nichos — nenhum grupo futuro fica sem produto.
# 32 termos: o coletor garante no mínimo 6 produtos por termo (32x6=192,
# dentro do teto de 200), para nenhuma categoria ficar vazia.
KW_PADRAO=[
 # Casa: organização de janeiro, utilidades, limpeza e eletros
 "organizador cozinha","organizador armario","air fryer","jogo de panelas",
 "kit potes hermeticos","aspirador de po",
 # Beleza: verão — protetor, skincare, perfume e hidratação
 "perfume feminino","protetor solar","skincare","serum vitamina c",
 "creme hidratante","esfoliante corporal",
 # Moda: verão — biquíni, vestido, sandália e acessórios
 "vestido feminino","biquini feminino","sandalia feminina","bolsa feminina",
 "blusa feminina","saia feminina","calca jeans feminina","lingerie feminina",
 # Saúde: projeto verão — suplementos e academia
 "whey protein","creatina","colageno","garrafa termica academia","medidor de pressao",
 # Pets
 "racao para gatos","racao para caes","brinquedo pet",
 # Eletrônicos: calor de janeiro pede ventilador
 "fone bluetooth","smartwatch","ventilador portatil",
 # Volta às aulas / Mamães & Kids
 "mochila escolar","carregador celular","caixa de som bluetooth","tenis feminino","maquiagem kit","cama mesa banho","brinquedo infantil",
]
KW=[k.strip() for k in E("KEYWORDS").split(",")] if E("KEYWORDS") else KW_PADRAO
ML_PCT=float(E("ML_COMMISSION_PCT","8"))  # estimativa; ajuste conforme a categoria
OUT=E("OUT","docs/products.json")

# Dor + inovação: produto que resolve um problema real ou é diferente do
# comum chama atenção no grupo e pode virar campeão, mesmo sem histórico
# gigante de vendas. Palavras no título que indicam isso ganham bônus.
DOR=["organizador","dispenser","suporte","adesivo","dobravel","dobrável",
 "portatil","portátil","eletrico","elétrico","automatico","automático",
 "sem fio","recarregavel","recarregável","multifuncional","3 em 1","2 em 1",
 "antiderrapante","impermeavel","impermeável","termico","térmico",
 "massageador","corretor","protetor","removedor","aspirador","mini"]
def bonus_dor(titulo):
    t=(titulo or "").lower()
    return min(sum(3 for k in DOR if k in t),12)
def score(sales,pct,rating,disc,stock,price=0,titulo=""):
    # Score viral: vendas + comissão + avaliação + desconto + faixa de
    # preço de impulso. Achadinho em conta vende no grupo; produto caro
    # só entra se vender muito e pagar bem.
    s=min(math.log10(sales+1)/4,1)*35+min(pct/20,1)*25
    s+=max(0,min((rating-3)/2,1))*15+min(disc/50,1)*10+(5 if 0<stock<=10 else 0)
    # Compra por impulso: o grupo decide em segundos. Preço baixo +
    # desconto visível + dor resolvida = clique. Produto caro precisa
    # pensar, e quem pensa não compra no grupo.
    if price:
        if price<=30: s+=14
        elif price<=50: s+=11
        elif price<=100: s+=6
        elif price<=200: s+=2
        elif price>400: s-=12
    s+=bonus_dor(titulo)
    return max(0,min(100,round(s)))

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
                  link=link,cat=kw,score=score(sold,ML_PCT,4.5,(o-p)/o*100 if o else 0,stock,p,i["title"])))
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
                  link=link,cat=kw,score=score(sold,ML_PCT,4.5,(o-p)/o*100 if o else 0,stock,p,i["title"])))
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
          link=n["offerLink"],cat=kw,score=score(n["sales"],rate*100,rt,0,99,p,n["productName"])))
    return out

LOJAS={"shopee","ml","amazon","shein","boticario","natura"}
def manual():
    # Produtos curados à mão (collector/manual_products.json): caminho das lojas
    # sem API de afiliado acessível hoje — Amazon (Creators API só após 10
    # vendas qualificadas em 30 dias), Shein (sem chave de API), Boticário e
    # Natura (link da loja/vitrine da Camila). Cada item precisa de link de
    # afiliada real dela; preço só entra se conferido na loja (price_display
    # false omite o preço da mensagem, ex.: regra da Amazon sem API).
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)),"manual_products.json")
    try: raw=json.load(open(path)).get("items",[])
    except Exception as e: print("manual erro:",e); return []
    out=[]; hoje=time.strftime("%Y-%m-%d")
    for i in raw:
        if i.get("store") not in LOJAS or not i.get("id") or not i.get("title") or not i.get("link"): continue
        if i.get("expires_at") and i["expires_at"]<hoje: continue
        p=float(i.get("price") or 0)
        if p<=0 and i.get("price_display") is not False: continue
        out.append(dict(id=i["id"],store=i["store"],title=i["title"],price=p,
          old=float(i.get("old") or p),sales=int(i.get("sales") or 0),
          pct=float(i.get("pct") or 0),commission=round(p*float(i.get("pct") or 0)/100,2),
          rating=i.get("rating"),stock=int(i.get("stock") or 99),image=i.get("image") or "",
          link=i["link"],cat=i.get("cat") or "curadoria",score=int(i.get("score") or 65),
          price_display=i.get("price_display") is not False,source="manual"))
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
# curadoria manual entra sempre (são os links das lojas sem API); o automático
# completa até o teto de 200
man=manual(); man_ids={i["id"] for i in man}
# Produtos do Mercado Livre coletados pela extensão do Chrome moram no
# products.json atual: a API do ML bloqueia coleta de servidor, então esta
# coleta automática NÃO pode apagá-los. Preserva os itens ml existentes que
# não vieram nesta rodada (a extensão renova quando a Camila coletar de novo).
prev_ml=[]
try:
    prev=json.load(open(OUT))
    novos={i["id"] for i in kept+rest}
    prev_ml=[i for i in prev.get("items",[])
             if i.get("store")=="ml" and i["id"] not in novos and i["id"] not in man_ids]
except Exception as e: print("preservar ML erro:",e)
# Queda de preço (promoção relâmpago de verdade): compara com o preço da
# coleta anterior; quem caiu ganha selo, preço antigo real e prioridade.
try:
    precos={i["id"]:i.get("price") for i in prev.get("items",[])}
    for i in kept+rest:
        antes=precos.get(i["id"])
        if antes and i["price"] and i["price"]<antes*0.95:
            i["old"]=antes; i["queda"]=round((1-i["price"]/antes)*100)
            i["score"]=min(100,i["score"]+10)
except Exception as e: print("queda de preco erro:",e)
fixos=man+prev_ml; fixos_ids={i["id"] for i in fixos}
items=sorted(fixos+[i for i in (kept+rest) if i["id"] not in fixos_ids][:max(0,200-len(fixos))],
             key=lambda x:-x["score"])
if items:  # nunca sobrescreve com lista vazia
    json.dump({"updated":time.strftime("%Y-%m-%d %H:%M:%S"),"items":items},open(OUT,"w"),ensure_ascii=False)
print(len(items),"produtos")
