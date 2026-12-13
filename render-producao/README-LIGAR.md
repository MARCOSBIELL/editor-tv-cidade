# Render no GitHub para o Editor TV Cidade — pacote pronto (13/12/2026)

Motivo: no teste de 13/12 17:01 o telefone do Daniel travou até no caminho
reserva ("a reprodução parou em 0:02 de 0:18. Nada foi salvo"). Renderizar
no navegador do celular não é confiável; a máquina gratuita do GitHub
renderizou o teste de 15s em 11s.

## Rota recomendada: repo PRIVADO de render + intermediário gratuito

Combinação das rotas (a) e (b):

1. **Repositório privado `MARCOSBIELL/tv-cidade-render`** (separado do editor
   público). Actions em repo privado no plano Free: US$ 12/mês de computação
   incluída = **2.000 minutos Linux/mês** (runner 2 vCPU/8 GB), 500 MB de
   artifacts. Um vídeo curto gasta ~1–3 min de job (setup + render): mesmo
   10 vídeos/dia = ~600 min/mês, folga grande. Sem cartão, o Actions
   simplesmente para ao esgotar a cota — sem cobrança surpresa.
2. **Intermediário Cloudflare Worker (plano Free, sem cartão)** segurando o
   token. Recebe o vídeo do editor, sobe o bruto como asset de uma release
   rascunho do repo privado, dispara o workflow, e entrega o pronto por link
   assinado que expira em 1h, apagando o asset. Bruto é apagado pelo próprio
   workflow ao terminar. Nada sensível em repo/artifact público; nenhum
   token na página do editor. (R2 foi descartado: exige cartão mesmo no
   grátis. Workers Free: 100 mil pedidos/dia, sem cartão.)
3. **Ponte imediata (rota c)** enquanto liga: Daniel renderiza no PC (já
   funcionou) ou manda o bruto pro Marcos/Cidinho e recebe pronto. Mensagem
   pronta em `mensagem-ponte-daniel.txt`.

Tempos esperados por vídeo curto (≤30s): upload do bruto (depende da
internet dele) + fila/setup do Actions ~30–60s + render ~15–40s no runner
privado (2 vCPU; o teste público de 4 vCPU fez 15s de vídeo em 11s) +
download. Total típico: **1–3 minutos**, contra travar e perder o trabalho.

## O que está pronto nesta pasta

- `repo/render_video.py` — render parametrizável (entrada, etiqueta,
  manchete máx. 2 linhas, autor, 1080x1920 ou 720x1280), padrão v4 completo.
  Testado localmente com vídeo sintético de 12s: overlay 9,9s + render 14,5s
  nesta VM limitada; frames conferidos (tarja/radar, bolinha+nome, área
  segura). Saída em `teste/`.
- `repo/assets/logo-emblem.png` — logo oficial (binário: subir pelo navegador
  ou git; o conector do Muse só empurra texto UTF-8).
- `workflow/render-producao.yml` — workflow de produção pronto para criar via
  navegador logado como Marcos (app do Muse não tem permissão de workflows).
  Aceita `input_asset_id=synthetic` para o primeiro teste sem material real.
- `intermediario/worker.js` — Worker completo (PIN por autor, limite 95 MB,
  link assinado 1h, apaga assets).
- `intermediario/editor-snippet.js` — trecho para ligar no botão "Gerar vídeo"
  do editor (um botão só pro Daniel: envia, mostra progresso, baixa pronto).
- Cópia do script também na branch `teste-render-actions` do repo do editor
  (`render-producao/render_video.py`), como reserva/prova.

## O que falta (conta/cliques do Marcos, guiado pelo agente principal)

1. Criar repo **privado** `tv-cidade-render` na conta MARCOSBIELL e uma
   release rascunho com tag `render-queue` (anotar o ID da release).
2. Subir `render_video.py` + `assets/logo-emblem.png` e criar
   `.github/workflows/render-producao.yml` colando o YAML pronto.
3. Rodar 1 teste com `input_asset_id=synthetic` e conferir o artifact.
4. Criar conta gratuita Cloudflare (sem cartão), publicar o Worker colando
   `worker.js`, cadastrar segredos: token fino do GitHub (só repo
   tv-cidade-render; Contents + Actions read/write), PINs e SIGN_SECRET;
   variáveis GH_OWNER/GH_REPO/RELEASE_ID.
5. Ligar o snippet no editor (botão Gerar vídeo → intermediário), mantendo o
   render no aparelho só como reserva opcional, e testar com o Daniel.

Nenhuma senha/cartão é pedido neste pacote; token e PINs só nos segredos do
Worker, nunca no chat nem na página pública.
