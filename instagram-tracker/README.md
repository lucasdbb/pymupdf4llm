# Instagram Follower Tracker

Ferramenta de uso pessoal para ver **quem um perfil seguiu** e **quem começou a segui-lo**
recentemente — inspirada no *New Follow Tracker* do DolphinRadar.

- Lista de **seguidores recentes** e **seguidos recentes**, do mais novo para o mais antigo
- Marcação de **mútuos** (segue de volta)
- Aba **Mudanças**: compara os dois últimos snapshots e mostra quem entrou / quem saiu
  (novos seguidores, unfollowers, quem o perfil começou/parou de seguir)
- Cache em SQLite para não bater no Instagram a toda hora

## Como funciona

O backend lê as listas de seguidores/seguidos de um perfil e salva um *snapshot* no SQLite.
A ordem devolvida pelo Instagram é a cronológica inversa (mais recente primeiro) — é isso que
dá a "lista de seguidos recentes". Cada vez que você atualiza, um novo snapshot é salvo e a
aba *Mudanças* compara com o anterior.

Há dois **provedores** para ler o Instagram (`SCRAPER_PROVIDER` no `.env`):

| | `instaloader` (padrão) | `apify` |
|---|---|---|
| Como lê | sessão logada da **sua** conta | API da [Apify](https://apify.com) (actor oficial) |
| Login na sua conta | sim | **não** |
| Risco para a sua conta | bloqueio temporário / verificação | nenhum |
| Perfis privados | se a sua conta os segue | não |
| Custo | grátis | US$ 0,002 por perfil lido no plano grátis (a partir de US$ 1,15/1.000 nos pagos); há crédito grátis mensal |

```
instagram-tracker/
├── backend/      FastAPI + SQLite (+ instaloader ou Apify)
└── frontend/     React + Vite
```

## Setup

### 1. Backend

```bash
cd instagram-tracker/backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

**Opção A — `instaloader` (sua conta).** Crie a sessão do Instagram **uma única vez** (vai
pedir a senha; suporta 2FA):

```bash
mkdir -p sessions
instaloader --login SEU_USUARIO --sessionfile sessions/SEU_USUARIO.session
```

Edite o `.env` com `IG_USERNAME=SEU_USUARIO` e `IG_SESSION_FILE=sessions/SEU_USUARIO.session`.

**Opção B — `apify` (sem login).** Crie uma conta em <https://apify.com>, copie o token em
*Settings → Integrations → API tokens* e edite o `.env`:

```
SCRAPER_PROVIDER=apify
APIFY_TOKEN=apify_api_xxxxxxxx
```

As listas vêm do actor oficial
[`apify/instagram-followers-following-scraper`](https://apify.com/apify/instagram-followers-following-scraper)
(só perfis públicos, cobra por perfil devolvido; `SCRAPE_LIMIT` limita o gasto por lista).
O cartão do perfil usa o endpoint público do Instagram e, se ele estiver limitado, o actor
[`apify/instagram-profile-scraper`](https://apify.com/apify/instagram-profile-scraper).

Suba a API:

```bash
uvicorn main:app --reload --port 8000
```

> Quer só ver a interface, sem logar no Instagram? Use `DEMO_MODE=true` no `.env`.

### 2. Frontend

```bash
cd instagram-tracker/frontend
npm install
npm run dev
```

Abra <http://localhost:5173>, digite um username e clique em **Revelar**.

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/health` | status, provedor ativo, modo demo |
| GET | `/api/profile/{username}` | dados básicos do perfil |
| GET | `/api/{username}/followers/recent?limit=50&refresh=false` | seguidores recentes |
| GET | `/api/{username}/following/recent?limit=50&refresh=false` | seguidos recentes |
| GET | `/api/{username}/changes?kind=followers\|following` | diff dos 2 últimos snapshots |
| GET | `/api/{username}/history` | snapshots salvos |
| GET | `/api/tracked` | perfis já consultados |

`refresh=true` força uma nova leitura no Instagram (ignora o cache de `CACHE_TTL_MINUTES`).

## Configuração (`backend/.env`)

| Variável | Padrão | Descrição |
|---|---|---|
| `SCRAPER_PROVIDER` | `instaloader` | `instaloader` (sua conta) ou `apify` (API, sem login) |
| `IG_USERNAME` | — | sua conta do Instagram (`instaloader`) |
| `IG_SESSION_FILE` | `sessions/session` | arquivo gerado pelo `instaloader --login` |
| `APIFY_TOKEN` | — | token da Apify (`apify`) |
| `APIFY_ACTOR` | `apify/instagram-followers-following-scraper` | actor das listas |
| `APIFY_PROFILE_ACTOR` | `apify/instagram-profile-scraper` | actor do cartão do perfil (fallback) |
| `APIFY_TIMEOUT_SECS` | `300` | tempo máximo esperando um run da Apify |
| `DB_PATH` | `tracker.db` | banco SQLite |
| `SCRAPE_LIMIT` | `200` | máximo de perfis lidos por lista |
| `CACHE_TTL_MINUTES` | `30` | reaproveita snapshot dentro desse tempo |
| `DEMO_MODE` | `false` | dados fictícios, sem acessar o Instagram |

## Cuidados

- Use com moderação: muitas requisições em pouco tempo podem gerar bloqueio temporário
  ("rate limit") ou pedido de verificação na sua conta. O cache existe para isso.
- Perfis privados só aparecem no `instaloader`, e só se a sua conta os segue.
- No `apify`, cada atualização de uma lista custa até `SCRAPE_LIMIT` perfis (padrão 200 ≈
  US$ 0,40 no plano grátis). O `maxItems` é enviado na chamada, então nunca cobra além disso.
- Ferramenta de uso pessoal; respeite os termos do Instagram e a privacidade de terceiros.
