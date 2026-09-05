# Instagram Follower Tracker

Ferramenta de uso pessoal para ver **quem um perfil seguiu** e **quem começou a segui-lo**
recentemente — inspirada no *New Follow Tracker* do DolphinRadar.

- Lista de **seguidores recentes** e **seguidos recentes**, do mais novo para o mais antigo
- Marcação de **mútuos** (segue de volta)
- Aba **Mudanças**: compara os dois últimos snapshots e mostra quem entrou / quem saiu
  (novos seguidores, unfollowers, quem o perfil começou/parou de seguir)
- Cache em SQLite para não bater no Instagram a toda hora

## Como funciona

O Instagram só entrega listas de seguidores/seguidos para quem está logado. O backend usa a
sessão da **sua** conta (via [instaloader](https://instaloader.github.io/)) para ler as listas
públicas de qualquer perfil e salva um *snapshot* no SQLite. A ordem devolvida pelo Instagram
é a cronológica inversa (mais recente primeiro) — é isso que dá a "lista de seguidos recentes".
Cada vez que você atualiza, um novo snapshot é salvo e a aba *Mudanças* compara com o anterior.

```
instagram-tracker/
├── backend/      FastAPI + instaloader + SQLite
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

Crie a sessão do Instagram **uma única vez** (vai pedir a senha; suporta 2FA):

```bash
mkdir -p sessions
instaloader --login SEU_USUARIO --sessionfile sessions/SEU_USUARIO.session
```

Edite o `.env` com `IG_USERNAME=SEU_USUARIO` e `IG_SESSION_FILE=sessions/SEU_USUARIO.session`.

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
| GET | `/api/health` | status / modo demo |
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
| `IG_USERNAME` | — | sua conta do Instagram |
| `IG_SESSION_FILE` | `sessions/session` | arquivo gerado pelo `instaloader --login` |
| `DB_PATH` | `tracker.db` | banco SQLite |
| `SCRAPE_LIMIT` | `200` | máximo de perfis lidos por lista |
| `CACHE_TTL_MINUTES` | `30` | reaproveita snapshot dentro desse tempo |
| `DEMO_MODE` | `false` | dados fictícios, sem acessar o Instagram |

## Cuidados

- Use com moderação: muitas requisições em pouco tempo podem gerar bloqueio temporário
  ("rate limit") ou pedido de verificação na sua conta. O cache existe para isso.
- Perfis privados só aparecem se a sua conta os segue.
- Ferramenta de uso pessoal; respeite os termos do Instagram e a privacidade de terceiros.
