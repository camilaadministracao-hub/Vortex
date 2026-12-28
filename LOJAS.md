# Lojas do Vórtex — como cada uma entra

Objetivo da Camila (15/12/2026): funcionar com Shopee, Mercado Livre,
Amazon, Shein, Boticário e Natura. Nem toda loja tem API de afiliado;
o Vórtex aceita as 6 no mesmo catálogo (`store`: shopee, ml, amazon,
shein, boticario, natura) e nos dois grupos (Garimpo das Amigas e
Promos da Cami).

## Automático hoje
- **Shopee** — API oficial de afiliados, coleta a cada 3h no GitHub. ✅
- **Mercado Livre** — credenciais prontas, mas a API bloqueia coleta vinda
  de servidor (403/429). Caminho: extensão do Chrome na sessão logada da
  Camila (v1.1.0 pronta, falta instalar e testar a 1ª coleta).

## Curadoria manual (collector/manual_products.json)
Para lojas sem API acessível, os produtos entram curados, com o link de
afiliada real da Camila. O coletor mistura a curadoria com o automático
e a curadoria sempre entra no catálogo. Campos por item: id, store,
title, price, old (opcional), link, image, cat, score, rating (opcional),
expires_at (opcional, AAAA-MM-DD) e price_display (false omite o preço
da mensagem). Preço só entra conferido na loja — nunca inventado.

- **Amazon** — Associados: a API de produtos (Creators API) exige conta
  aprovada + 10 vendas qualificadas nos últimos 30 dias. Até lá: links
  manuais com a tag da Camila e `price_display: false` (sem API, a Amazon
  não permite mostrar preço fora do link dela). Precisa dela: tag de
  associada (formato nome-20) e os produtos que quer divulgar.
- **Shein** — sem chave de API para afiliados. Caminhos: programa no app
  (validando rede social) gerando links no centro de afiliados, ou Admitad
  com deeplink. Precisa dela: confirmar se já é afiliada aprovada e mandar
  os links (ou o ID de afiliada).
- **Boticário** — revenda (Minha Loja Digital). Em 27/12/2026 ela mandou
  https://minhaloja.grupoboticario.com.br/revendedor , mas esse endereço é
  genérico (sem o identificador dela) — falta o link completo de
  compartilhamento da loja dela para a curadoria creditar as vendas.
- **Natura** — loja dela registrada em 27/12/2026:
  https://short.natura.com/camilacardozo (verificado: abre a "Minha Loja"
  da Natura). Produtos entram na curadoria com links dessa loja.

## Ordem sugerida
1. Shopee (já roda) + Mercado Livre (instalar extensão e testar).
2. Natura ON e Shein (cadastro rápido, curadoria entra na hora).
3. Amazon (tag + curadoria; API depois das 10 vendas em 30 dias).
4. Boticário (depende de MEI ou revenda).
