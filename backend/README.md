# Backend do Aurora Insights

API FastAPI + Pandas que calcula os indicadores do desafio e entrega um payload
por perfil. A IA (DeepSeek) só explica os números; ela nunca calcula.

## Como executar

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate          # Windows
pip install -r requirements.txt
cp .env.example .env            # preencha DEEPSEEK_API_KEY
uvicorn app.main:app --reload --port 8000
```

- Base de dados: `../dados/desafio-2-dashboards/` (lida e validada no startup).
- Sem `DEEPSEEK_API_KEY`, a API responde `origem="fallback"` — a demo funciona.
- Limite de custo: no máximo 10 chamadas de IA por minuto por IP; acima disso a
  resposta sai em fallback determinístico, sem chamar a DeepSeek.
- Variáveis: `DEEPSEEK_API_KEY`, `DEEPSEEK_MODEL`, `DEEPSEEK_TIMEOUT_MS`,
  `CORS_ORIGINS`, `NIVEL_DE_LOG`.
- Testes: `pip install -r requirements-dev.txt` e `python -m pytest` (nenhum
  teste chama a rede; o `TestClient` sobe a aplicação com a base real).
- Relatório da base: `python -m app.data.validation`.

## Endpoints

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/api/health` | status, hash da base e resumo da validação |
| GET | `/api/profiles` | os quatro perfis da demo, com escopo resolvido |
| GET | `/api/dashboard/{perfil}?mes=AAAA-MM` | painel do perfil (mês padrão: último completo) |
| POST | `/api/insights` | `{perfil, pergunta?, mes?}` → texto da IA ou fallback |

O escopo **nunca** vem do cliente: a URL carrega o identificador do perfil e o
servidor resolve o recorte em `usuarios.csv`. `POST /api/insights` recusa campos
extras (422), inclusive `escopo`.

O perfil `bianca` é a visão do próprio vendedor: o recorte é a pessoa
(`vendedor_id`), e não a loja. Nessa visão não há ranking de colegas, a comparação
ano a ano não existe (a base anterior é por loja) e o alerta é sobre a própria
meta.

## Mapa dos módulos

```text
app/
├── main.py            composição: logging, handlers, middleware, routers
├── config.py          AS_OF, corte de dados, caminhos, chave via env
├── erros.py           catálogo das exceções de domínio (código + status)
├── handlers.py        handlers globais: exceção -> status -> JSON
├── middleware.py      id da requisição, tempo e log; relança a exceção
├── registro.py        configuração e nomes dos canais de log
├── data/
│   ├── loader.py      leitura falha-fechada dos 7 CSVs, hash da base
│   └── validation.py  erros / avisos / observações da base
├── services/
│   ├── metricas.py    TODAS as fórmulas do LEIAME (fonte única)
│   ├── perfis.py      identificador de perfil -> perfil + escopo
│   ├── escopos.py     escopo -> lojas (polimórfico, ABC)
│   ├── rankings.py    ranking de lojas ou de vendedores (polimórfico, ABC)
│   ├── paineis.py     monta o payload do dashboard (não calcula indicador)
│   ├── contexto.py    recorte do payload enviado à IA + allowlists
│   ├── provedores.py  provedor de insights (ABC): IA e determinístico
│   ├── insights.py    orquestra: tenta a IA, cai no determinístico
│   ├── deepseek_client.py  HTTP com timeout, retry limitado, chave só no header
│   ├── fallback.py    resumo determinístico por template
│   └── formatacao.py  moeda, percentual, variação (pt-BR)
├── routes/            health.py, dashboards.py, insights.py
└── schemas/           dashboard.py, insights.py, erros.py
```

## Tratamento de erros

Toda resposta de erro tem o mesmo formato:

```json
{
  "detail": "perfil desconhecido: 'bianca'. Disponíveis: marcos, patricia, diego.",
  "codigo": "PERFIL_DESCONHECIDO",
  "requisicao_id": "9f3c1a2b7d10"
}
```

`detail` é a mensagem (mesma chave do formato padrão do FastAPI); `codigo` é o
valor estável que o frontend deve testar; `requisicao_id` aparece também no
cabeçalho `X-Request-ID` e na linha de log da requisição.

| Situação | Status | `codigo` |
| --- | --- | --- |
| perfil fora do mapa | 404 | `PERFIL_DESCONHECIDO` |
| escopo que não resolve | 404 | `ESCOPO_INVALIDO` |
| mês fora da base | 400 | `MES_FORA_DA_BASE` |
| corpo/parâmetro inválido | 422 | `REQUISICAO_INVALIDA` |
| rota inexistente | 404 | `ERRO_HTTP` |
| base indisponível | 503 | `DADOS_INDISPONIVEIS` |
| falha inesperada | 500 | `ERRO_INTERNO` |

Divisão de responsabilidade: o **middleware** cuida do que é transversal (id,
tempo, log) e relança a exceção; os **exception handlers** traduzem o tipo do
erro em status e JSON. Nada de stack trace, caminho local ou chave na resposta.

## Pontos de extensão

- **Novo formato de `escopo`:** uma classe em `services/escopos.py` + registro em
  `RESOLVEDORES`. Nenhuma classe existente muda.
- **Novo tipo de ranking:** uma classe em `services/rankings.py` + entrada em
  `CONSTRUTORES`.
- **Novo provedor de texto (outra IA, cache, template):** implementar
  `ProvedorDeInsights.gerar` em `services/provedores.py`.
- **Novo erro de domínio:** uma classe em `erros.py` com `codigo` e
  `status_http`. O handler global já sabe respondê-la.
- **Nova regra de validação da base:** uma função em `data/validation.py`
  adicionada ao pipeline de `validar_dados_aurora`.

## Contrato de dados

- dinheiro com 2 casas; proporções como fração com 4 casas (`0,9638 = 96,38%`);
- `null` significa "não existe para este recorte", nunca zero;
- cada indicador carrega a fórmula de origem;
- mês incompleto vem com `periodo.parcial = true` e `dias_com_dados`.
