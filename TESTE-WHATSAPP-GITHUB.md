# Teste do piloto automático no GitHub Actions — passo a passo

> Objetivo: descobrir, sem gastar nada, se o WhatsApp do Vórtex consegue
> rodar no GitHub Actions (grátis) em vez de um servidor pago.
> O teste NÃO envia ofertas. No modo `conexao`, nada é enviado a ninguém.

## O que o teste vai responder

1. **O WhatsApp conecta a partir do GitHub?** Na VM da Muse a conexão
   ficava em loop `connecting → close 408`. Se no GitHub acontecer o
   mesmo, o GitHub também está bloqueado e o caminho é outro
   (Fly.io com cartão e teto de US$ 5, ou Oracle como empresa).
2. **O sender enxerga os grupos?** Se conectar, o teste lista os grupos
   e mostra o JID real do Garimpo das Amigas (hoje está o placeholder
   `COLE_AQUI_O_ID@g.us` no `worker/config.json`).
3. **O worker escolhe as ofertas certas?** Roda 1 slot em modo
   simulação (`DRY_RUN=1`): só imprime as ofertas que enviaria.

## Arquivos deste teste

| Arquivo | O que faz |
|---|---|
| `.github/workflows/test-whatsapp.yml` | O workflow do teste (manual, sem agendamento) |
| `worker/worker.py` | Ganhou o modo `RUN_ONCE=1`: roda 1 slot e sai |
| `.gitignore` | Impede subir `sender/auth/` (sessão do WhatsApp), `.env` e banco de dados |

## 1. Subir os arquivos para o GitHub

O repositório é `camilaadministracao-hub/Vortex` (branch `main`).
Suba pela web, como nas outras vezes:

- `.github/workflows/test-whatsapp.yml` (novo)
- `worker/worker.py` (substituir)
- `worker/config.json` (substituir — agora com o agente do grupo)
- `worker/agents.json` (novo — agente Garimpo das Amigas)
- `worker/AGENTES.md` (novo — guia dos agentes por grupo)
- `.gitignore` (novo, na raiz)
- `TESTE-WHATSAPP-GITHUB.md` (novo, na raiz — este guia)

⚠️ **Não suba** `sender/auth/creds.json` — é a sessão parcial da
tentativa que falhou na VM da Muse. O `.gitignore` novo já bloqueia
essa pasta.

## 2. Criar o secret do número (antes da primeira execução)

GitHub → repositório Vortex → **Settings → Secrets and variables →
Actions → New repository secret**:

- Nome: `PAIR_NUMBER`
- Valor: o número do WhatsApp que vai enviar, **só dígitos, com código
  do país**. Exemplo: `5551999999999`

Ideal: um **número secundário**. O Baileys não é o WhatsApp oficial;
existe risco de banimento do número. Se ainda não tem o segundo número,
o teste pode ser feito com o seu — mas saiba do risco e não use o modo
`envio-teste` para o grupo grande até o piloto estar aprovado.

Opcional: secret `SENDER_TOKEN` (uma senha longa). Se não criar, o
teste usa `vortex-teste-123`.

## 3. Rodar o teste

1. GitHub → **Actions → teste-whatsapp → Run workflow**.
2. `modo`: deixe **`conexao`**.
3. `test_jid`: deixe em branco.
4. Clique em **Run workflow**.
5. **Fique com o celular na mão.** Abra o log do job e procure:

```
==================================================
CODIGO DE PAREAMENTO: ABCD-1234
Digite este código no WhatsApp: Aparelhos conectados > Conectar com número de telefone
==================================================
```

6. No WhatsApp: **Aparelhos conectados → Conectar um aparelho →
   "Conectar com número de telefone"** → digite o código.
7. O teste espera até 9 minutos. O código expira se demorar: aí é só
   rodar o workflow de novo que sai um código novo.

## 4. Como saber se passou ou falhou

### ✅ Passou

- Log mostra `WhatsApp conectado!`
- Log mostra a lista de grupos, com o Garimpo das Amigas e o `id`
  dele (termina em `@g.us`). Anote esse JID.
- Log mostra o slot de teste: `slot Garimpo das Amigas [mulheres]: N
  enviados de M elegíveis` com as ofertas impressas como `[DRY]`.
- Job termina verde.

**Próximos passos se passar:**
1. Baixe o artifact **`wa-auth`** da execução.
2. Gere o base64: `base64 -w0 wa-auth.tar.gz` (no Linux) e crie o
   secret `WA_AUTH_B64` com esse valor. **Depois apague o artifact.**
3. Nas próximas execuções o sender restaura a sessão e não precisa
   parear de novo.
4. Coloque o JID real no `worker/config.json` (trocar
   `COLE_AQUI_O_ID@g.us`).
5. Rode o modo `envio-teste` com o `test_jid` = seu número pessoal
   (`5551999999999@s.whatsapp.net`) para confirmar o envio de 1
   mensagem.
6. Só então criamos o `autopilot.yml` com agendamento nos horários
   combinados (09:00, 12:30, 19:00 e 20:00).

### ❌ Falhou

- Log mostra loop `EVENTO CONEXAO: connecting` → `close code=408`
  por 9 minutos, e o job termina com erro: *"WhatsApp não conectou"*.
- Ou: nenhum código de pareamento aparece e o sender nunca fica
  `ready`.

**Significado:** o IP do GitHub também está bloqueado para o WhatsApp,
igual à VM da Muse. Não adianta insistir no GitHub para o envio.
Próximas opções, nesta ordem: Fly.io Free (cartão, teto de US$ 5/mês)
ou Oracle como empresa (C&C Soluções Digitais).

## 5. Modo envio-teste (só após o modo conexao passar)

Antes de qualquer oferta ir para o grupo, você recebe **1 oferta real**
no seu número pessoal, formatada pelo agente do Garimpo, exatamente como
chegaria no grupo — abertura, produto, preço, link e aviso final. Nada
vai para o grupo nessa etapa, e o envio de teste não consome o cooldown
nem o limite diário do grupo.

1. Actions → teste-whatsapp → Run workflow → modo **`envio-teste`**.
2. `test_jid`: seu número pessoal com `@s.whatsapp.net`
   (ex.: `5551999999999@s.whatsapp.net`) **ou** um grupo de teste
   (`...@g.us`).
3. Chega **1 oferta** no destino. Confira como ficou: texto, quebras de
   linha, preço, link e aviso. Se algo estiver estranho, me avisa antes
   de ligar o piloto de verdade. Nunca coloque o JID do Garimpo aqui
   até o piloto real estar aprovado.

## Custos

- Repositório público: GitHub Actions **grátis, sem limite de minutos**.
- O teste dura no máximo 15 minutos por execução.
- Nada é cobrado. Nenhum cartão é pedido.
