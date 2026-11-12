# Aurora Insights

Dashboard personalizado para a Rede Aurora: cada pessoa vê o seu recorte em uma
interface que simula o WhatsApp, com os números calculados no backend e a IA
usada apenas para explicar e recomendar — nunca para calcular.

O projeto entrega duas superfícies:

| Tela | Endereço | O que é |
| --- | --- | --- |
| Painel | `http://localhost:3000/` | o resumo de segunda-feira do perfil, com meta, indicadores, ranking, destaques e alertas |
| Conversa | `http://localhost:3000/conversa` | o simulador de WhatsApp, com o resumo e perguntas livres respondidas pela IA |

O painel aceita `?perfil=<identificador>` (por exemplo, `/?perfil=patricia`) e a
conversa tem um atalho “Ver painel de …” para abrir o painel do perfil ativo.

## Perfis da demo

O cenário é a manhã de segunda-feira, 02/11/2026 (último dia com dados:
01/11/2026).

| Identificador | Pessoa | Papel | Escopo resolvido no servidor |
| --- | --- | --- | --- |
| `marcos` | Marcos Albuquerque | Diretor | rede inteira (120 lojas) |
| `patricia` | Patrícia Lemos | Gerente regional | regional R1 (20 lojas) |
| `diego` | Diego Furtado | Gerente de loja | loja L004 |
| `bianca` | Bianca Rocha | Vendedora | a própria carteira (C0031) |

O escopo **nunca** vem do cliente: a URL carrega só o identificador do perfil e o
servidor resolve o recorte em `usuarios.csv`. A visão da vendedora não tem
ranking de colegas nem comparação ano a ano, e a comissão só é exibida para o
próprio perfil.

## Requisitos

- Python 3.11 ou superior
- Node.js 20 ou superior
- Nenhum banco de dados: os CSVs são lidos em memória no startup

## Como executar

### 1. Backend (porta 8000)

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
cp .env.example .env            # opcional: preencha DEEPSEEK_API_KEY
uvicorn app.main:app --reload --port 8000
```

Sem `DEEPSEEK_API_KEY`, a API continua respondendo: o texto do resumo sai do
mecanismo de fallback determinístico e o payload informa `origem="fallback"`.

Variáveis lidas de `backend/.env` (que não é versionado):

| Variável | Padrão | Para que serve |
| --- | --- | --- |
| `DEEPSEEK_API_KEY` | vazio | chave da IA; sem ela, o resumo é determinístico |
| `DEEPSEEK_MODEL` | `deepseek-chat` | modelo usado nas chamadas |
| `DEEPSEEK_TIMEOUT_MS` | `15000` | tempo máximo de espera pela IA |
| `CORS_ORIGINS` | `http://localhost:3000` | origens do frontend liberadas |

### 2. Frontend (porta 3000)

```bash
cd frontend
npm install
npm run dev
```

Abra `http://localhost:3000`. Use esse endereço, e não `127.0.0.1` nem o IP da
rede: o backend libera CORS apenas para `http://localhost:3000` por padrão.

Variáveis opcionais do frontend:

| Variável | Padrão | Para que serve |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | endereço da API |
| `NEXT_PUBLIC_USAR_MOCKS` | desligado | `true` usa a fixture da demo, sem backend |

> **Um servidor Next por pasta.** `next dev` e `next build`/`next start` escrevem
> no mesmo `.next`. Se dois processos rodarem ao mesmo tempo, o segundo sobe em
> outra porta e os chunks do primeiro passam a responder 400. Antes de trocar de
> modo, pare o servidor atual.

## Endpoints

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/api/health` | status, data de referência e hash da base |
| GET | `/api/profiles` | os quatro perfis da demo, com escopo resolvido |
| GET | `/api/dashboard/{perfil}?mes=AAAA-MM` | painel do perfil (mês padrão: último completo) |
| POST | `/api/insights` | `{perfil, pergunta?, mes?}` → texto da IA ou fallback |

Toda resposta de erro segue o mesmo formato (`detail`, `codigo`,
`requisicao_id`). O contrato completo está em
[`backend/README.md`](backend/README.md).

## Testes

```bash
cd backend  && python -m pytest
cd frontend && npm test && npm run typecheck
```

- A suíte do backend não chama a rede: a IA é testada com cliente fake.
- O teste de integração do frontend é opt-in e só roda com a API no ar:
  `cd frontend && AURORA_API_URL=http://127.0.0.1:8000 npx vitest run tests/integracao-api.test.ts`

## Dados

Os CSVs ficam em `dados/desafio-2-dashboards/` e não são alterados pelo projeto.
A leitura é falha-fechada: schema, tipos e chaves são validados no startup, e o
relatório de qualidade sai com `python -m app.data.validation`.

Regras de leitura que a interface respeita:

- `null` significa “não existe para este recorte”, nunca zero;
- novembro é mês parcial (1 de 30 dias) e nunca é lido como atingimento fechado;
- lojas de rua não abrem aos domingos, e isso não é lacuna de dado;
- quando uma loja do escopo tem menos dias com venda que as do mesmo regime, o
  `meta_info` declara a lacuna (por exemplo, a L044 em outubro).

## Estrutura

```text
├── backend/          FastAPI + Pandas: fórmulas, escopos, painéis e IA
├── frontend/         Next.js 15: painel (/) e simulador de conversa (/conversa)
├── dados/            base do desafio — intocada
├── apresentacao/     slides, roteiro dos perfis e link do vídeo
├── prompts/          histórico dos prompts (regra do AGENTS.md)
├── BRIEFING.md       o desafio e as regras da seleção
└── DIARIO.md         decisões, erros e aprendizados de cada dia
```

## Roteiro e validação

- [`apresentacao/roteiro-dos-perfis.md`](apresentacao/roteiro-dos-perfis.md):
  o que cada perfil deve mostrar, com os números esperados e como conferir.
- [`backend/README.md`](backend/README.md): contrato, erros e pontos de extensão.
- [`prompts/ds-code/`](prompts/ds-code/): registro dos pedidos por dia.

## Sobre o desafio

Programa de Estágio FullStore — Desafio 2, “O número certo, onde a pessoa já
está”. Prazo de entrega: commits até 13/11/2026, 18h (horário de Brasília).
O uso de IA é liberado, e o histórico de prompts fica em `prompts/`; o
`DIARIO.md` é escrito pelo participante, com o que foi tentado, decidido, o que
deu errado e o que foi aprendido. Nenhum commit do projeto deve conter segredos:
a chave da DeepSeek fica só em `backend/.env`, que está no `.gitignore`.
