import os, json, time, random, sqlite3, requests, datetime as dt
from zoneinfo import ZoneInfo
TZ=ZoneInfo("America/Sao_Paulo")
CONFIG_PATH=os.getenv("CONFIG","config.json")
C=json.load(open(CONFIG_PATH))
SENDER=os.getenv("SENDER_URL","http://sender:3000"); H={"x-token":os.getenv("SENDER_TOKEN","")}
DRY=os.getenv("DRY_RUN","1")=="1"; URL=os.getenv("PRODUCTS_URL","")
db=sqlite3.connect("data/vortex.db"); db.execute("create table if not exists sends(id integer primary key,pid,grp,ts real,status,err)"); db.execute("create table if not exists meta(k text primary key, v text)"); db.commit()

# ---------------------------------------------------------------- agentes (estilo por grupo)
# Cada grupo pode ter um "agente": identidade, tom de voz, paleta, regras de
# curadoria e rotina (bom dia / encerramento). O estilo fica em agents.json,
# ao lado do config.json; o grupo aponta para ele com "agent": "<id>".
# Sem agente, a mensagem segue o formato genérico antigo.
def _load_agents_file():
    p=os.path.join(os.path.dirname(os.path.abspath(CONFIG_PATH)),"agents.json")
    if os.path.exists(p):
        try: return json.load(open(p))
        except Exception as e: print("agents.json inválido:",e)
    return {}
AGENTS=_load_agents_file()
def agent_for(g):
    if not g.get("agent"): return None
    a=AGENTS.get(g["agent"])
    if a is None:
        print(f"aviso: agente '{g.get('agent')}' não existe, usando formato genérico para {g.get('name')}")
    return a

# ---------------------------------------------------------------- segmentos
# Cada segmento define COMO filtrar os produtos para um grupo.
#   include_keywords: o produto precisa ter PELO MENOS UMA dessas palavras
#                     no título (vazio = aceita qualquer título).
#   exclude_keywords: palavras que SEMPRE tiram o produto (ex.: infantil).
#   soft_exclude_keywords: palavras que tiram o produto, SALVO se o título
#                     também tiver uma palavra de exclude_exceptions
#                     (ex.: "masculino" tira, mas "tênis feminino
#                     masculino" fica, porque tem "feminino").
#   exclude_exceptions: palavras que salvam o produto do soft_exclude.
#   stores: lojas aceitas (null = usa o global de config.json).
#   min_score: score mínimo do produto (ausente = usa o global).
#   label: nome bonito do segmento (só para exibição).
SEGMENTS_DEFAULT={
 "geral":{"label":"Geral (todos os produtos)","include_keywords":[],"exclude_keywords":[],"soft_exclude_keywords":[],"exclude_exceptions":[],"stores":None,"min_score":None},
 "mulheres":{"label":"Mulheres — público feminino","include_keywords":[],"exclude_keywords":["infantil","criança","crianças"],"soft_exclude_keywords":["masculino","masculina","menino","homem"],"exclude_exceptions":["feminino","feminina","mulher","para ela"],"stores":None,"min_score":60},
 "casa":{"label":"Casa e cozinha","include_keywords":["aspirador","eletrodomésticos","eletrodomesticos","utilidades","limpeza","móveis","moveis","decoração","decoracao","airfryer","air fryer","cozinha","pote","marmita","organizador","geladeira","cesto","forma","panela","prateleira","estante","gancho","fritadeira","forro","manteiga","sacola","etiqueta","suporte","tampa","bambu","hermético","hermetico","dispenser","porta ovos","porta frios","escorredor","liquidificador","batedeira","cafeteira","chaleira","microondas","forno","fogão","fogao","banheiro","quarto","sala","varal"],"exclude_keywords":["natal","natalino","natalina","papai noel","guirlanda","pisca-pisca","presépio","presepio","panetone","boneco de neve"],"soft_exclude_keywords":[],"exclude_exceptions":[],"stores":None,"min_score":55},
 "beleza":{"label":"Beleza e cuidado pessoal","include_keywords":["body splash","vitamina c","esfoliante","beleza","maquiagem","make","skincare","shampoo","condicionador","creme","hidratante","perfume","esmalte","batom","sérum","serum","cabelo","escova","secador","chapinha","protetor solar","base","blush","rímel","rimel","cílios","cilios","unha","cutícula","cuticula","sabonete","banho"],"exclude_keywords":["natal","natalino","natalina","papai noel","guirlanda","pisca-pisca","presépio","presepio","panetone","boneco de neve"],"soft_exclude_keywords":[],"exclude_exceptions":[],"stores":None,"min_score":55},
 "pets":{"label":"Pets","include_keywords":["pet","cachorro","cão","cao","gato","ração","racao","coleira","guia","caminha","arranhador","areia","comedouro","bebedouro","petisco","casinha"],"exclude_keywords":["natal","natalino","natalina","papai noel","guirlanda","pisca-pisca","presépio","presepio","panetone","boneco de neve"],"soft_exclude_keywords":[],"exclude_exceptions":[],"stores":None,"min_score":55},
 "saude":{"label":"Saúde","include_keywords":["proteína","proteina","cápsulas","capsulas","colágeno","colageno","creatina","shake","whey","suplemento","saúde","saude","ortopédic","ortopedic","pressão","pressao","termômetro","termometro","massageador","palmilha","postura","joelho","coluna","dor","fisioterapia","oxímetro","oximetro","umidificador","inalador","curativo","faixa"],"exclude_keywords":["natal","natalino","natalina","papai noel","guirlanda","pisca-pisca","presépio","presepio","panetone","boneco de neve"],"soft_exclude_keywords":[],"exclude_exceptions":[],"stores":None,"min_score":55},
 "eletronicos":{"label":"Eletrônicos","include_keywords":["smartwatch","relógio inteligente","relogio inteligente","fone","earbud","tws","caixa de som","carregador","cabo","teclado","mouse","câmera","camera","webcam","notebook","tablet","celular","smartphone","echo","alexa","tv","monitor","impressora","drone","console","videogame","controle"],"exclude_keywords":["natal","natalino","natalina","papai noel","guirlanda","pisca-pisca","presépio","presepio","panetone","boneco de neve"],"soft_exclude_keywords":[],"exclude_exceptions":[],"stores":None,"min_score":55},
 "moda":{"label":"Moda e calçados","include_keywords":["cinto","acessórios","acessorios","salto","tênis","tenis","sapato","sapatênis","sapatenis","sandália","sandalia","chinelo","vestido","blusa","calça","calca","bermuda","short","saia","bolsa","mochila","óculos","oculos","boné","bone","meia","cadarço","cadarco","roupa","camiseta","camisa","jaqueta","casaco","biquíni","biquini","lingerie"],"exclude_keywords":["natal","natalino","natalina","papai noel","guirlanda","pisca-pisca","presépio","presepio","panetone","boneco de neve"],"soft_exclude_keywords":[],"exclude_exceptions":[],"stores":None,"min_score":55},
 "natal":{"label":"Natal","include_keywords":["natal","natalino","natalina","papai noel","árvore de natal","arvore de natal","pisca","guirlanda","decoração natalina","decoracao natalina"],"exclude_keywords":[],"soft_exclude_keywords":[],"exclude_exceptions":[],"stores":None,"min_score":50},
}
def _load_segments_file():
    p=os.path.join(os.path.dirname(os.path.abspath(CONFIG_PATH)),"segments.json")
    if os.path.exists(p):
        try: return json.load(open(p))
        except Exception as e: print("segments.json inválido:",e)
    return {}
SEGMENTS=dict(SEGMENTS_DEFAULT)
SEGMENTS.update(_load_segments_file())   # segments.json (exemplo) pode ampliar
SEGMENTS.update(C.get("segments") or {}) # config.json manda por último

# ---------------------------------------------------------------- grupos
# Formato novo: {"jid","name","segment"} — formato antigo (só a string do
# JID) continua funcionando e usa o segmento padrão ("geral").
def normalize_groups():
    gs=[]
    for g in C.get("groups") or []:
        if isinstance(g,str):
            gs.append({"jid":g,"name":g,"segment":C.get("default_segment","geral")})
        elif isinstance(g,dict) and g.get("jid"):
            d={"jid":g["jid"],"name":g.get("name") or g["jid"],
               "segment":g.get("segment") or C.get("default_segment","geral"),
               "agent":g.get("agent")}
            # Calendário por grupo: cada grupo pode ter seus próprios dias,
            # horários (gerais e por dia da semana), volume e intervalo.
            # O que o grupo não definir, herda da configuração global.
            for k in ("per_slot","daily_limit","min_score","times","times_by_day","days","jitter"):
                if k in g: d[k]=g[k]
            gs.append(d)
    return gs
GROUPS=normalize_groups()

def segment_for(g):
    name=g.get("segment") or "geral"
    seg=SEGMENTS.get(name)
    if seg is None:
        print(f"aviso: segmento '{name}' não existe, usando 'geral' para {g.get('name')}")
        seg=SEGMENTS["geral"]; name="geral"
    eff={
      "include_keywords": list(seg.get("include_keywords") or []),
      # exclusão global (config antiga) + exclusão do segmento: sempre tiram
      "exclude_keywords": list(dict.fromkeys(list(C.get("exclude_keywords") or [])+list(seg.get("exclude_keywords") or []))),
      "soft_exclude_keywords": list(seg.get("soft_exclude_keywords") or []),
      "exclude_exceptions": list(seg.get("exclude_exceptions") or []),
      "stores": seg.get("stores") if seg.get("stores") is not None else C.get("stores"),
      "min_score": seg.get("min_score") if seg.get("min_score") is not None else C.get("min_score",60),
    }
    if "min_score" in g: eff["min_score"]=g["min_score"]
    return name, eff

def matches(p, eff, agent=None):
    if p.get("score",0) < eff["min_score"]: return False
    if eff["stores"] and p.get("store") not in eff["stores"]: return False
    # Curadoria do agente: nota mínima quando o produto tem avaliação.
    # Produto sem informação suficiente não é publicado (regra do agente).
    if agent:
        mr=(agent.get("curation") or {}).get("min_rating")
        if mr is not None and p.get("rating") is not None and p["rating"] < mr: return False
    t=(p.get("title") or "").lower()
    inc=eff["include_keywords"]
    if inc and not any(k.lower() in t for k in inc): return False
    if any(k.lower() in t for k in eff["exclude_keywords"]): return False
    soft=[k for k in eff["soft_exclude_keywords"] if k.lower() in t]
    if soft and not any(k.lower() in t for k in eff["exclude_exceptions"]):
        return False
    return True

# ---------------------------------------------------------------- envio
def load():
    r=requests.get(URL,timeout=30); r.raise_for_status(); return r.json()["items"]
def next_opener(agent, grp):
    # Varia a abertura e não repete a última usada no grupo (a última fica
    # guardada no banco, então a rotação sobrevive entre execuções).
    ops=(agent.get("voice") or {}).get("openers") or []
    if not ops: return ""
    row=db.execute("select v from meta where k=?",(f"opener:{grp}",)).fetchone()
    last=int(row[0]) if row else -1
    choices=[i for i in range(len(ops)) if i!=last] or list(range(len(ops)))
    i=random.choice(choices)
    db.execute("insert or replace into meta(k,v) values(?,?)",(f"opener:{grp}",str(i))); db.commit()
    return ops[i]
def text(p, agent=None, grp=""):
    title=(p.get("title") or "")[:80]
    price=p["price"]; old=p.get("old") or price
    if agent is None:
        return f"🔥 {title}\n💰 R$ {price:.2f}\n👉 {p['link']}"
    store=(p.get("store") or "").lower()
    sl=C.get("store_links") or {}
    def br(v): return f"{v:,.2f}".replace(",","X").replace(".",",").replace("X",".")
    if store=="shopee":
        op=next_opener(agent,grp); lines=([op,""] if op else [])+[f"🛍️{title}",""]
        if old>price:
            lines.append(f"*😱🔻 {round((1-price/old)*100)}% DE DESCONTO*")
            lines.append(f"De: ~R$ {br(old)}~")
            lines.append(f"💥 *Por: R$ {br(price)}*")
        else: lines.append(f"💸por R$ {br(price)} 🔥")
        lines+=["",f"🛒 {p['link']}"]
        if sl.get("shopee_cupons"): lines+=["",f"🏷️ RESGATE OS CUPONS: {sl['shopee_cupons']}"]
        if sl.get("shopee_vip"): lines+=["","👑 ASSINE SHOPEE VIP E TENHA OFERTAS EXCLUSIVAS:",sl["shopee_vip"]]
        return "\n".join(lines)
    if store=="amazon":
        op=next_opener(agent,grp); lines=([op,""] if op else [])+[f"🛍️{title}",""]
        if p.get("price_display") is not False and price:
            if old>price: lines.append(f"~de R$ {br(old)}~")
            lines.append(f"💸por R$ {br(price)} 🔥")
        lines+=["",f"Compre aqui: {p['link']}"]
        if sl.get("amazon_prime"): lines+=["",f"👑 *VIRE PRIME*: O primeiro mês é gratuito e pode cancelar quando você quiser {sl['amazon_prime']}"]
        if sl.get("amazon_ofertas"): lines+=["",f"*🔥APROVEITE TODAS AS OFERTAS QUE SELECIONAMOS:* {sl['amazon_ofertas']}"]
        lines+=["","*afiliado"]
        return "\n".join(lines)
    lines=[]
    op=next_opener(agent, grp)
    if op: lines.append(op)
    lines.append("")
    lines.append(f"🛍️ {title}")
    # Preço anterior só quando confirmado (maior que o preço atual).
    # price_display false omite o preço (ex.: Amazon sem API não permite
    # mostrar preço fora do link servido por ela).
    if p.get("price_display") is not False and price:
        if old>price: lines.append(f"💰 De R$ {old:.2f} por R$ {price:.2f}")
        else: lines.append(f"💰 R$ {price:.2f}")
    lines.append(f"👉 {p['link']}")
    disc=agent.get("disclaimer")
    if disc: lines.append(""); lines.append(f"⚠️ {disc}")
    return "\n".join(lines)
def ok_to_send(pid,g,limit):
    now=time.time()
    if db.execute("select 1 from sends where pid=? and grp=? and status='ok' and ts>?",(pid,g,now-C["cooldown_hours"]*3600)).fetchone(): return False
    d0=dt.datetime.now(TZ).replace(hour=0,minute=0,second=0).timestamp()
    n=db.execute("select count(*) from sends where grp=? and status='ok' and ts>?",(g,d0)).fetchone()[0]
    return n<limit
def send(g,p,agent=None):
    msg=text(p,agent,g["jid"])
    err=""
    for a in range(3):
        try:
            if DRY: print("[DRY]",g["name"]); print(msg); print("---"); return log(p,g["jid"],"dry","dry")
            img=p.get("image") if a==0 else None
            r=requests.post(SENDER+"/send",headers=H,json={"jid":g["jid"],"text":msg,"image":img},timeout=60)
            if r.ok: log(p,g["jid"],"ok",""); return True
            print("tentativa",a+1,"falhou",r.status_code,r.text[:200])
            err=r.text; print("erro de envio:",r.status_code,err[:300])
        except Exception as e: err=str(e)
        time.sleep(30*(a+1))
    log(p,g["jid"],"falha",err); return False
def pick_daily(v):
    # Mensagem de rotina muda todo dia: lista gira pelo dia do ano.
    if isinstance(v,list) and v:
        return v[dt.datetime.now(TZ).timetuple().tm_yday % len(v)]
    return v
def send_text(g, txt, kind):
    # Mensagem de rotina do agente (bom_dia / encerramento): uma vez por dia.
    key=f"{kind}:{g['jid']}:{dt.datetime.now(TZ).date()}"
    if db.execute("select 1 from meta where k=?",(key,)).fetchone(): return False
    if DRY:
        print("[DRY]",g["name"],f"({kind})"); print(txt); print("---")
    else:
        try:
            r=requests.post(SENDER+"/send",headers=H,json={"jid":g["jid"],"text":txt},timeout=60)
            if not r.ok: print(f"falha {kind}:",r.text); return False
        except Exception as e: print(f"falha {kind}:",e); return False
    db.execute("insert or replace into meta(k,v) values(?,?)",(key,"1")); db.commit()
    return True
def log(p,g,st,err):
    db.execute("insert into sends(pid,grp,ts,status,err) values(?,?,?,?,?)",(p["id"],g,time.time(),st,err)); db.commit()
def times_today(g=None):
    # Horários do grupo (se ele tiver os seus) ou os globais.
    src=g if (g and (g.get("times") or g.get("times_by_day"))) else C
    tbd=src.get("times_by_day") or {}
    return tbd.get(str(dt.datetime.now(TZ).weekday()), src.get("times") or C["times"])
def days_for(g=None):
    return (g or {}).get("days") or C["days"]
def slot(only=None):
    items=load()
    now_hm=dt.datetime.now(TZ).strftime("%H:%M")
    # FORCE_ROUTINE=first|last serve só para testar a rotina sem esperar o horário.
    force=os.getenv("FORCE_ROUTINE","")
    # TEST_JID: modo teste de envio — manda 1 oferta real para um número de
    # teste (ex.: o seu) em vez do grupo. O envio fica registrado com o JID
    # de teste, então não consome o cooldown nem o limite diário do grupo.
    test_jid=os.getenv("TEST_JID","")
    for g in GROUPS:
        if g.get("paused"): continue
        if only is not None and g["jid"] not in only: continue
        # Teste direto num grupo: TEST_JID é o JID do grupo e só ele roda,
        # com o agente/segmento dele. Teste num número: primeiro grupo.
        if test_jid.endswith("@g.us") and g["jid"]!=test_jid: continue
        today=times_today(g)
        agent=agent_for(g)
        seg_name, eff = segment_for(g)
        dest=dict(g)
        if test_jid:
            dest["jid"]=test_jid
            dest["name"]=g["name"]+" (teste p/ você)"
        # Rotina do agente: bom dia no 1º horário do dia, encerramento no último.
        is_first = force=="first" or (bool(today) and now_hm==min(today))
        is_last = force=="last" or (bool(today) and now_hm==max(today))
        routine=(agent or {}).get("routine") or {}
        if agent and is_first and routine.get("bom_dia"):
            _bd=pick_daily(routine["bom_dia"]); _cp=(C.get("store_links") or {}).get("shopee_cupons")
            if _cp: _bd=_bd+f"\n\n🏷️ *Cupons do dia na Shopee:* {_cp}"
            send_text(g, _bd, "bom_dia")
        per_slot=1 if test_jid else g.get("per_slot", C.get("per_slot",3))
        daily=g.get("daily_limit", C.get("daily_limit",10))
        sel=[p for p in items if matches(p,eff,agent)]
        fs=[s.strip().lower() for s in os.getenv("FORCE_STORES","").split(",") if s.strip()]
        if fs:
            picked=[]
            for st in fs:
                cand=[p for p in sel if (p.get("store") or "").lower()==st]
                if cand: picked.append(cand[0])
                else: print("sem elegível da loja",st)
            sel=picked; per_slot=len(picked)
        n=0; fails=0; seen=set()
        for p in sel:
            core=" ".join((p.get("title") or "").lower().split()[:4])
            if core in seen: continue
            seen.add(core)
            if n>=per_slot: break
            if not ok_to_send(p["id"],dest["jid"],daily): continue
            # No teste para o próprio número, vai só texto (sem imagem):
            # baixar a imagem pode travar o envio e a mensagem para si
            # mesmo nem sempre aparece com foto.
            pp=dict(p, image=None) if test_jid and not test_jid.endswith("@g.us") else p
            # Anti-bloqueio: qualquer falha de envio pausa o slot na
            # hora. Insistir depois de erro é o comportamento que
            # derruba número; melhor perder o horário que o número.
            if not send(dest,pp,agent):
                fails+=1
                print("falha de envio, pulando produto | produto:", (p.get("title") or "")[:80],"| falhas:",fails)
                if fails>=2:
                    print("ANTI-BLOQUEIO: 2 falhas seguidas, slot pausado"); break
                continue
            fails=0
            n+=1
            if not test_jid:
                time.sleep(random.uniform(*(g.get("jitter") or C["jitter"])))
        if agent and is_last and routine.get("encerramento"):
            send_text(g, pick_daily(routine["encerramento"]), "encerramento")
        print(f"slot {g['name']} [{seg_name}]{' agente:'+g['agent'] if g.get('agent') else ''}: {n} enviados de {len(sel)} elegíveis")
        # Teste de envio: 1 oferta de 1 grupo só, e sai. Sem isso ele
        # manda uma oferta por grupo configurado para o número de teste.
        if test_jid: break
done=set()
print("worker ativo | DRY_RUN =",DRY,"| grupos:",", ".join(f"{g['name']}({g.get('segment')}/{g.get('agent') or 'sem-agente'})" for g in GROUPS))
# Modo teste (GitHub Actions): RUN_ONCE=1 executa um slot e sai, em vez de
# ficar em loop esperando o horário. Seguro com DRY_RUN=1: só imprime.
if os.getenv("RUN_ONCE")=="1":
    print("RUN_ONCE: executando um slot e saindo")
    only=os.getenv("ONLY_GROUP","")
    rotina=os.getenv("ROUTINE","")
    if rotina in ("bom_dia","encerramento"):
        # Mensagem de rotina em horário fixo (08:00 / 22:00), sem ofertas.
        for g in GROUPS:
            if only and g["jid"]!=only: continue
            ag=agent_for(g); r=(ag or {}).get("routine") or {}
            if r.get(rotina): send_text(g,pick_daily(r[rotina]),rotina)
    else:
        try: slot(only={only} if only else None)
        except Exception as e: print("erro slot:",e)
    raise SystemExit(0)
while True:
    now=dt.datetime.now(TZ); hm=now.strftime("%H:%M")
    # Cada grupo dispara no seu próprio calendário: só entram neste slot
    # os grupos cujo dia/horário de agora bate com a agenda deles.
    due={g["jid"] for g in GROUPS
         if now.weekday() in days_for(g) and hm in times_today(g)
         and (now.date(),hm,g["jid"]) not in done}
    if due:
        for jid in due: done.add((now.date(),hm,jid))
        try: slot(only=due)
        except Exception as e: print("erro slot:",e)
    time.sleep(20)
