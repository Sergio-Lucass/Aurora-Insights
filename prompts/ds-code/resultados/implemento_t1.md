## T1 concluída — esqueleto do backend

### Arquivos criados

| Arquivo | Papel |
| :--- | :--- |
| `backend/app/config.py` | Configuração única: `AS_OF = 2026-11-02`, corte dos dados `2026-11-01`, caminho de `dados/desafio-2-dashboards`, CORS e credenciais via ambiente |
| `backend/app/main.py` | App FastAPI, CORS restrito por origem, registro das rotas |
| `backend/app/routes/health.py` | `GET /api/health` |
| `backend/app/__init__.py`<br>`backend/app/routes/__init__.py` | Pacotes explícitos |
| `backend/requirements.txt` | Só o que a T1 usa: `fastapi`, `uvicorn`, `pydantic`, `python-dotenv` |
| `backend/.env.example` | Modelo das variáveis (sem chave real); `.env` continua ignorado |
| `prompts/ds-code/2026-11-08.md` | Registro do seu pedido, conforme `AGENTS.md` |

backend/.venv/ e app/__pycache__/ foram gerados na execução — ambos já cobertos pelo .gitignore (verificado com git check-ignore).

### Decisões técnicas

1. Data de referência fixa, não relógio. as_of_date e data_cutoff são constantes de configuração. Sem isso, a demo mudaria de resultado a cada dia e o “resumo de segunda” deixaria de ser reproduzível.
2. Estrutura mínima, sem pasta vazia. Criei routes/ porque já tem conteúdo. services/ e schemas/ não foram criados: entram na T3/T4 junto com o código que os usa, para não versionar esqueleto especulativo.
3. Dependências por etapa. pandas (T2) e httpx (T5) serão adicionados em seus próprios commits, para manter “uma ideia por commit”.
4. CORS configurável por ambiente em vez de *, para não abrir a API além do frontend local.
5. **.env.example sem segredo**, apenas nomes de variáveis — a chave só existe em backend/.env, que não entra no repositório.

### Testes executados

| Verificação | Resultado |
| :--- | :--- |
| `uvicorn app.main:app` sobe | OK |
| `GET /api/health` | `200` → `{"status":"ok","as_of_date":"2026-11-02","data_cutoff":"2026-11-01","data_dir_found":true}` |
| Caminho da base resolve (sem ler os CSVs ainda) | `data_dir_found: true` |
| CORS com `Origin: http://localhost:3000` | header devolvido |
| CORS com origem não autorizada | header **não** devolvido |
| `GET /docs` | `200` |
| `GET /api/dashboard/diretor` (ainda não implementado) | `404` — esperado nesta etapa |
| `.env` e `.venv` ignorados pelo Git | confirmado via `git check-ignore` |

Problema encontrado: fastapi não estava instalado no ambiente (havia só pandas). Resolvido com venv local em backend/.venv (ignorado pelo Git) em vez de instalar globalmente.

Nenhuma operação de Git foi executada; a árvore está com backend/ e prompts/ds-code/2026-11-08.md como não rastreados.

Commit sugerido: chore: cria esqueleto do backend FastAPI — inclua backend/ e prompts/ds-code/2026-11-08.md no mesmo commit, como pede o AGENTS.md.

---

## O que eu realmente preciso que você responda

Sinceramente: nada agora. A T1 não dependia de nenhuma das 12 perguntas. Eu as listei antes para não decidir por você em pontos irreversíveis, mas a maioria não é irreversível — e o projeto já tem resposta para elas:

- P.A. (§1): o LEIAME.md é o dicionário de indicadores da base. Vou usar peças ÷ vendas como “P.A.” (fórmula do dicionário) e expor peças ÷ atendimentos com nome próprio, sem chamar de P.A. Você só confere na revisão da T3/T4 — se não gostar, é uma linha.
- Domingo, novembro parcial, L044, 8 lojas sem base anterior (§2, §3, §6): são casos de rótulo e de tratar ausente como ausente. Decido na T2/T3 e você vê o efeito no payload.
- Data fixa, três perfis, sem testes de UI (§9, §8, §10): seguem o que o projeto pede. Mantenho.
- Registro de prompt (§11): o AGENTS.md manda registrar; registrei.

Só duas coisas realmente precisam de você, e só quando chegarmos nelas:

1. Na T5: a DEEPSEEK_API_KEY no seu backend/.env e o nome do modelo que sua conta usa. Sem isso eu implemento e valido com falha simulada (fallback), mas não testo a chamada real.
2. Na T8: uma olhada no texto do envio de segunda-feira — 01/11 é domingo e 11 lojas de rua estão fechadas. Eu vou montar o resumo como “fechamento de outubro + semana 26/10–01/11 + domingo como nota”, e quero seu “ok” porque isso é conteúdo que a banca vai ler.

Uma terceira, opcional, na T4: se você quer que o Diego veja a comissão estimada do time, ou só o atingimento. O briefing proíbe o vendedor ver a comissão do colega, mas é omisso quanto ao gerente. Meu padrão, se você não disser nada, é mostrar atingimento e não comissão de terceiros.

Lembrete do AGENTS.md: a anotação no DIARIO.md é sua — não escrevo por você.

Aguardo sua revisão no VS Code. Quando quiser seguir, a T2 é a camada de dados (loader + validation), sem tocar em nada existente.