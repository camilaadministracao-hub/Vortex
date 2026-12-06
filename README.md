# OmniAffiliate • Motor Vortex (R$ 0)
GitHub Actions coleta → products.json → GitHub Pages (vitrine) → Worker na VM Oracle Free → Sender Baileys → grupos.

## 1. GitHub (coleta + vitrine)
1. Crie repo público e suba esta pasta.
2. Settings > Pages > Deploy from branch > main /docs.
3. Settings > Secrets and variables > Actions: ML_CLIENT_ID, ML_CLIENT_SECRET (app em developers.mercadolivre.com.br), ML_MATT_TOOL, ML_MATT_WORD (seus IDs do programa de afiliados), SHOPEE_APP_ID, SHOPEE_SECRET (Shopee Affiliate Open API). Variable opcional KEYWORDS (separadas por vírgula).
4. Actions > coletar > Run workflow. Confira docs/products.json.

## 2. VM 24/7 (Oracle Cloud Always Free, Ubuntu)
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
git clone SEU_REPO && cd SEU_REPO && cp .env.example .env && nano .env
docker compose up -d --build sender && docker compose logs -f sender   # escaneie o QR (WhatsApp > Aparelhos conectados)
curl -H "x-token: SENHA" localhost:3000/groups   # copie os IDs (...@g.us) para worker/config.json
docker compose up -d --build worker   # começa em DRY_RUN=1 (só imprime)
Teste com docker compose logs -f worker; depois mude DRY_RUN=0 no .env e rode docker compose up -d.

## Cuidados
- Baileys não é oficial: use um número secundário, poucos envios/dia, jitter alto. Risco de banimento existe.
- Backup da pasta data/auth (sessão) e data/vortex.db (histórico).
- Se a busca do ML retornar 403, confira o token/app; nunca é sobrescrito com lista vazia.

## 3. Login e banco (Supabase gratuito)
1. supabase.com > New project (plano Free).
2. SQL Editor > cole e rode o conteudo de supabase.sql.
3. Authentication > Providers > Email ligado (para testes, desligue Confirm email).
4. Project Settings > API: copie Project URL e anon public key para CFG no inicio do script de docs/index.html
   (SUPABASE_URL e SUPABASE_KEY). A anon key e publica por desenho; quem protege os dados e o RLS do SQL acima.
5. Suba para o GitHub. Com SUPABASE_URL vazio, o app roda em modo local, sem login.
Notas: o Secret da Shopee nunca e enviado ao banco (fica so no aparelho). O plano ainda e escolhido livremente na tela:
ao ligar a cobranca, trave o plano no servidor.
