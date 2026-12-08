# Agentes por grupo — estilo de cada grupo no Vórtex

Cada grupo de WhatsApp pode ter o seu **agente**: identidade, tom de voz,
paleta, regras de curadoria e rotina. O piloto usa o agente do grupo para
escrever as mensagens — sem agente, usa o formato genérico antigo.

## Como funciona

- Os agentes ficam em `worker/agents.json` (um arquivo, vários agentes).
- Cada grupo em `worker/config.json` aponta para o seu agente:
  `{"jid": "...@g.us", "name": "Garimpo das Amigas", "segment": "mulheres", "agent": "garimpo-das-amigas"}`
- Um mesmo agente pode servir a mais de um grupo; um grupo tem um só agente.
- Grupo novo sem `agent` funciona normalmente, no formato genérico.

## O que o agente controla

| Parte | Efeito no piloto |
|---|---|
| `voice.openers` | Abertura da oferta, variando a cada envio sem repetir a última (a rotação fica guardada no banco) |
| `disclaimer` | Linha final de toda oferta |
| `curation.min_rating` | Produto com avaliação abaixo disso não entra (só vale quando o produto tem avaliação) |
| `curation.old_price_only_if_higher` | "De R$ X por R$ Y" só aparece quando o preço anterior é maior que o atual |
| `routine.bom_dia` | Mensagem enviada no 1º horário do dia, uma vez por dia |
| `routine.encerramento` | Mensagem enviada no último horário do dia, uma vez por dia |
| `palette`, `slogan`, `personality`, `categories`, `rules` | Guardados para a vitrine, as artes e o app — o texto do WhatsApp não usa a paleta |

## Regras que o worker já cumpre sozinho

- Nunca inventa preço, desconto, avaliação ou link: tudo vem do catálogo.
- Não publica produto sem informação suficiente.
- Não usa urgência falsa: não há "últimas unidades" nem "só hoje" no texto.
- O benefício do produto não é inventado: se o catálogo não traz, não aparece.

## Como criar um agente novo (exemplo)

1. Copie o bloco `garimpo-das-amigas` em `agents.json` e mude o id
   (ex.: `achadinhos-pets`), o nome, o slogan, a paleta e as aberturas.
2. Ajuste `curation` (ex.: outro `min_rating`) e a `routine`, se quiser
   bom dia e encerramento diferentes.
3. Em `config.json`, adicione o grupo com `"agent": "achadinhos-pets"` e
   o `segment` do nicho dele.
4. Teste com `RUN_ONCE=1 DRY_RUN=1` antes de ligar o envio de verdade:
   o teste imprime as mensagens exatamente como chegariam no grupo.

## Formato da mensagem com agente

```
{abertura variada}

🛍️ {produto}
💰 De R$ {anterior} por R$ {atual}   (ou só R$ {atual}, se não há preço anterior confirmado)
👉 {link}

⚠️ {disclaimer}
```

## Arquivos

- `worker/agents.json` — agentes cadastrados (hoje: `garimpo-das-amigas`).
- `worker/config.json` — grupos e qual agente cada um usa.
- `worker/worker.py` — `agent_for()`, `next_opener()`, `text()`,
  `send_text()` e a rotina em `slot()`.
