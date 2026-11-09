# 1. Resumo do briefing

Contexto. Programa de Estágio FullStore (06/11/2026). Quatro desafios na Rede Aurora — rede fictícia de moda feminina com 120 lojas (shopping e rua), ~42 franqueados e ~900 vendedores. O participante escolhe
um desafio e tem uma semana até a apresentação (commits até 13/11/2026, 18h).

Desafio escolhido pelo prompt: Desafio 2 — “O número certo, onde a pessoa já está” (dashboards personalizados com IA).

Problema. A Aurora gera muito dado (vendas por loja/vendedor/dia, meta, ticket, P.A., conversão), mas o painel é pouco usado. O gerente tira print e cola no grupo; a regional monta planilha à mão toda
segunda; o diretor recebe números diferentes para a mesma pergunta. Cada perfil precisa de um recorte diferente, com permissões diferentes, e ninguém quer “abrir um sistema”.

Objetivo da solução. Entregar, por meio de uma interface que simula o WhatsApp Web, um “resumo de segunda-feira” (e respostas a perguntas) personalizado por perfil — com números calculados de forma
determinística no backend e IA usada apenas para explicar/recomendar, nunca para calcular.

Critérios de avaliação (do briefing). Demo funcionando (vídeo), história do começo ao fim, clareza do problema e de quem sofre com ele, e uso consciente de IA. A banca não avaliará código nesta etapa. Não é
necessário login, cadastro nem deploy.

Cenário da demo. Manhã de segunda-feira, 02/11/2026, com três pessoas: Marcos (diretor), Patrícia (regional R1) e Diego (loja L004).

---

# 2. Análise dos documentos

| Documento | O que encontrei | Impacto no projeto |
| --- | --- | --- |
| `BRIEFING.md` | 4 desafios; glossário do varejo; definição do Desafio 2; cenário da demo; regras da seleção | Fonte principal do problema e das métricas |
| `AGENTS.md` | Commits pequenos e coesos (1 ideia); não reescrever histórico; registrar prompts em `prompts/<ferramenta>/AAAA-MM-DD.md`; o diário é do participante (a IA não escreve); só dados fictícios; segredos em `.env` | Restringe o fluxo: commits manuais, prompt registrado por tarefa |
| `README.md` | Repositório base do desafio; pastas `dados/`, `apresentacao/`, `prompts/`; IA liberada com histórico de prompts; prazo 13/11/2026 | Nada a instalar/estruturar além do previsto |
| `CLAUDE.md` | Delega a `AGENTS.md`; registro automático de prompts no Claude Code | Aqui a ferramenta é outra: registro manual em `prompts/ds-code/` |
| `DIARIO.md` | Template com Tentei / Decidi / Deu errado / Aprendi | Só o participante escreve |
| `dados/README.md` | 4 pastas de desafio; CSVs com vírgula, ponto decimal, UTF-8 | Formato confirmado na inspeção |
| `dados/desafio-2-dashboard s/LEIAME.md` | Dicionário de arquivos, quem é quem, **fórmulas dos indicadores**, regra de rateio da meta, semântica de `escopo`, DDD 00, lojas de rua fechadas aos domingos | Fonte normativa das fórmulas |
| `prompts/README.md`, `prompts/chats.md` | Histórico de prompts; links de ChatGPT/Gemini de 08/11/2026 | Já iniciado pelo participante |
| `.gitignore` | Ignora `.env`, `node_modules/`, `.next/`, `.venv/`, `__pycache__/`, `dist/`, `build/`, e `.dscode/` | Segredos e artefatos já protegidos |

Divergências entre documentos e interpretação adotada

| # | Divergência | Interpretação adotada |
| --- | --- | --- |
| D1 | Glossário do briefing: “P.A. (peças por atendimento)”; `LEIAME.md`: “P.A. = peças ÷ **vendas**” | Adoto a fórmula do `LEIAME.md` (dicionário da base) para o rótulo **P.A.**, e exponho separadamente **peças por atendimento** (peças ÷ atendimentos) com nome explícito, para não misturar conceitos. Precisa da sua aprovação (§10). |
| D2 | Briefing: “90 dias de vendas”; base real: **93 dias** (01/08/2026 a 01/11/2026) | Uso 93 dias. Nenhum recorte será descrito como “90 dias”. |
| D3 | `LEIAME.md`: “931 vendedores ativos”; `vendedores.csv`: 1.095 pessoas | 931 = vendedores ativos com `papel = vendedor`; os 120 **gerentes também vendem** (aparecem nas vendas) mas não têm meta individual. Total de pessoas ativas em loja em 01/11/2026 = 1.051. |
| D4 | `LEIAME.md`: “42 franqueados”; `lojas.csv` tem 43 valores distintos em `franqueado` | 42 franqueados reais + 1 valor institucional `Loja própria (franqueadora)`. |
| D5 | Briefing: “não abrir um sistema” × stack pedida (Next + FastAPI) | A interface simula o canal de mensagem; o “sistema” continua sendo o backend. A simulação é a entrega, não integração real com WhatsApp/Meta. |
| D6 | `AGENTS.md` manda registrar prompts em arquivo; esta rodada proíbe gerar arquivos | Nesta rodada **não criei arquivo**. O registro em `prompts/ds-code/AAAA-MM-DD.md` deve entrar no commit da primeira tarefa de implementação. |

---

# 3. Inventário da base de dados (`dados/desafio-2-dashboards/`)

Todos os arquivos: CSV, separador ,, decimal ., UTF-8, datas em ISO AAAA-MM-DD.

| Arquivo | Linhas de dados | Colunas (tipo) | Granularidade / chave |
| --- | --- | --- | --- |
| `lojas.csv` | 120 | `loja_id` (str, PK), `nome`, `cidade`, `uf`, `regional_id`, `regional`, `gerente_regional`, `franqueado`, `tipo` (shopping/rua), `gerente_loja`, `inauguracao` (data), `abre_domingo` (sim/não) | 1 linha por loja |
| `vendedores.csv` | 1.095 | `vendedor_id` (str, PK), `nome`, `loja_id` (FK), `cargo` (vendedor 975 / gerente 120), `data_admissao` (data), `data_desligamento` (data, 1.051 nulos) | 1 linha por pessoa; inclui desligados |
| `usuarios.csv` | 1.101 | `usuario_id` (PK), `nome`, `papel`, `escopo`, `vendedor_id` (50 nulos), `whatsapp`, `email` | 1 linha por destinatário autorizado |
| `vendas_diarias_vend edor.csv` | 80.136 | `data` (data), `loja_id`, `vendedor_id`, `valor_vendido` (float), `vendas` (int), `pecas` (int), `atendimentos` (int) | **(vendedor × dia trabalhado)** — sem duplicatas |
| `metas_loja.csv` | 480 | `loja_id`, `mes` (`2026-08`…`2026-11`), `meta_valor` (float) | (loja × mês) = 120 × 4 |
| `metas_vendedor.csv` | 3.750 | `vendedor_id`, `loja_id`, `mes`, `dias_escalados` (int 1–27), `meta_valor` (float) | (vendedor × mês); só `cargo = vendedor` |
| `vendas_loja_ano_ant erior.csv` | 10.262 | `data`, `loja_id`, `valor_vendido`, `vendas`, `pecas` | (loja × dia), 02/08/2025–02/11/2025, **sem `atendimentos`** |

Distribuições verificadas: 6 regionais × 20 lojas (R1…R6); 109 lojas de shopping e 11 de rua; usuarios.papel = vendedor 931, gerente 120, franqueado 42, regional 6, treinamento 1, diretoria 1.
Datas: vendas de 01/08/2026 a 01/11/2026 (93 dias distintos); base anterior de 02/08/2025 a 02/11/2025 (93 dias), exatamente 364 dias antes — 100% das datas têm equivalente no ano anterior.

---

# 4. Relacionamentos identificados

lojas (loja_id) 1─N vendedores (loja_id)
lojas (loja_id) 1─N metas_loja (loja_id, mes)
vendedores (vendedor_id) 1─N vendas_diarias_vendedor (vendedor_id)  ── e ──> lojas (loja_id)
vendedores (vendedor_id) 1─N metas_vendedor (vendedor_id, mes)
vendas_diarias_vendedor (loja_id, data) ──> vendas_loja_ano_anterior (loja_id, data − 364 dias)
usuarios (vendedor_id) 0..1─1 vendedores (vendedor_id)
lojas.gerente_loja → vendedores.nome  (nome do gerente, não FK)
usuarios.escopo → rede | regional_id | lista de loja_id | loja_id | vendedor_id

Verificações executadas (nenhuma falha):

- 0 chaves órfãs: vendedores.loja_id, vendas.loja_id, vendas.vendedor_id, metas_*.loja_id/vendedor_id, usuarios.vendedor_id.
- 120/120 lojas com gerente_loja presente em vendedores.nome; 120 pessoas com cargo = gerente, uma por loja.
- 0 transferências de loja; em todas as linhas de venda a loja coincide com a loja da meta do mês.
- SUM(metas_vendedor.meta_valor) == metas_loja.meta_valor em 480/480 loja-mês (diferença apenas de arredondamento, ±R$0,04). A regra do rateio por dias_escalados foi confirmada numericamente (ex.: L004/out,
meta 317.200 × 27/210 = 40.782,86 por vendedor com 27 dias).
- Sem linhas de venda antes da admissão nem depois do desligamento.

Limitações estruturais dos relacionamentos

1. Não existe FK formal para gestor/franqueado — só nome e escopo textual.
2. vendas_loja_ano_anterior **não tem atendimentos** → não há conversão no ano anterior.
3. Apenas 112 lojas têm base anterior (8 lojas inauguradas em 2026: L020, L035, L051, L061, L063, L067, L076, L077) → comparação ano a ano só para base comparável de 112 lojas.
4. Gerente vende mas não tem meta individual → o atingimento da loja inclui as vendas do gerente, enquanto o rateio de metas entre vendedores o exclui. Isso precisa ser declarado na interface.

---

# 5. Qualidade dos dados

O que está limpo

- Zero nulos inesperados: só vendedores.data_desligamento (1.051 ativos — esperado) e usuarios.vendedor_id (50 gestores/franqueados/regional/diretoria — esperado).
- Zero linhas duplicadas em todos os arquivos; zero duplicidade em (data, vendedor_id), (data, loja_id), (loja_id, mes), (vendedor_id, mes).
- Zero valores negativos; vendas ≤ atendimentos sempre; pecas ≥ vendas sempre; máximos plausíveis (conversão 1,0; P.A. 7,0; ticket R$ 1.309,76).
- Metas completas: 120 lojas × 4 meses; rateio consistente.

Pontos que exigem tratamento explícito (não são erros, mas afetam cálculo)

| Item | Evidência | Tratamento proposto |
| --- | --- | --- |
| Dias escalados sem venda | 5.731 linhas (7,2% de 80.136) com R$ 0,00 — 1.681 a 2.075 por mês | **Manter** (fazem parte do denominador de conversão e de dias trabalhados); nunca tratar como nulo |
| Dias sem atendimento | 872 linhas com `atendimentos = 0` | Conversão indefinida (divisão por zero) → excluir do numerador/denominador **e** sinalizar “sem atendimento” |
| Lojas de rua fechadas aos domingos | 11 lojas com 79 dias; 0 venda em 01/11 nas 11 | Comparações diárias e “resumo de ontem” precisam considerar o fechamento |
| Lacuna na L044 | 76 dias: faltam as 14 datas de domingo **+ 20, 21 e 22/10** (ter–qui), sem explicação na base | Tratar como **ausente** (não como zero) e excluir dessas comparações; registrar na validação |
| Novembro incompleto | Só 01/11 (domingo): R$ 877.923 = **2,2%** da meta de novembro (R$ 39.436.000); 125 vendedores sem linha no mês | **Nunca** exibir novembro como “atingimento do mês”; rotular “1 de 30 dias” |
| Gerentes sem meta | 120 gerentes, 9.465 linhas de venda sem `meta_valor` (12 deles só com 3 meses de venda, por admissão recente) | Atingimento individual só para `cargo = vendedor`; meta de loja usa vendas totais |
| Base anterior incompleta | 112 de 120 lojas; sem atendimentos | Rótulo “base comparável: 112 lojas”; YoY só de valor, volume e preço médio |
| Arredondamento | Diferenças de R$ 0,01–0,04 em somas de metas | Arredondamento explícito e único na borda da API (2 casas), documentado |
| Codificação | Acentos em UTF-8 (aparecem corrompidos só no console Windows) | Ler com `encoding="utf-8"`; não “corrigir” os arquivos |

---

# 6. Indicadores por perfil

Legenda: ✅ calculável com a base · ⚠️ calculável com ressalva · ❌ sem dados suficientes.

## Marcos — diretoria, `escopo = rede` (120 lojas)

| Indicador | Fórmula (LEIAME) | Status |
| --- | --- | --- |
| Faturamento do mês / por dia / por semana | Σ `valor_vendido` | ✅ (out/26: R$ 33.866.189,59) |
| Atingimento da meta (loja e rede) | valor ÷ meta do mês | ✅ (out/26: **96,4%**; 78 de 120 lojas abaixo de 100%, 22 abaixo de 90%) |
| Ticket médio | valor ÷ vendas | ✅ (out/26: R$ 312,15) |
| P.A. | peças ÷ vendas | ✅ (out/26: 1,885) |
| Peças por atendimento | peças ÷ atendimentos | ⚠️ (não está no glossário; disponível na base) |
| Preço médio | valor ÷ peças | ✅ |
| Taxa de conversão | vendas ÷ atendimentos | ✅ (out/26: 35,7%) |
| Ranking de regionais / lojas | ordenação por atingimento e por variação | ✅ |
| Comparação ano anterior | mesma janela − 364 dias | ⚠️ só 112 lojas e sem conversão (out/26 vs out/25: +5,3%) |
| Evolução diária/semanal | série por data | ✅ (rede: −3,1% na semana de 26/10–01/11 vs 19–25/10) |
| Headcount ativo | `data_admissao ≤ as_of < data_desligamento` | ✅ (1.051 em 01/11) |
| Margem, lucro, categoria/produto, estoque, tráfego, devoluções, custo de pessoal | — | ❌ |

## Patrícia — regional R1, `escopo = R1` (20 lojas)

Tudo de Marcos no recorte das 20 lojas, mais:

| Indicador | Status |
| --- | --- |
| Atingimento por loja em R1 | ✅ (R1 out/26: R$ 6.327.503,39 / 6.245.200 = **101,3%**; ticket R$ 330,06; P.A. 1,828; conversão 35,4%) |
| Ranking R1 e distância para a meta | ✅ (piores: L012 90,6%, L003 94,9%, L020 95,0%, L011 95,8%, L019 96,9%) |
| Variação semana a semana e dia a dia | ✅ (R1: −6,9% na semana; quedas de valor: L017 −27,5%, L018 −25,9%, L001 −20,8%) |
| Queda de conversão (priorização de visita) | ✅ (L018 −4,9 p.p., L009 −4,3 p.p., L005 −3,9 p.p.) |
| Comparação com a média da rede | ✅ |
| Composição por tipo de loja (shopping × rua) | ✅ |
| Desempenho por vendedor da regional | ⚠️ existe, mas é escopo de gerente (não expor na visão da regional sem decisão, §10) |
| Ano anterior por loja | ⚠️ 112 lojas no total; subconjunto de R1 precisa ser calculado |
| Motivo da queda (clima, reforma, férias) | ❌ não há dado de contexto |

## Diego — gerente da L004, `escopo = L004`

| Indicador | Status |
| --- | --- |
| Atingimento da loja no mês | ✅ (out/26: R$ 326.697,48 / 317.200 = **103,0%**; 8º de 20 em R1) |
| Meta × realizado por vendedor (com rateio por escala) | ✅ (metas individuais existem, rateadas por `dias_escalados`) |
| Ticket, P.A., preço médio e conversão por vendedor | ✅ (Bianca: conversão 51,0% com P.A. 1,26 e ticket R$ 228,14; Kaique 29,8% e Vanessa 29,4% de conversão; Lucas, admitido em 01/09, 30,7% de conversão e 60,2% da meta) |
| Dias escalados × dias com venda | ✅ (Vanessa 22, Lucas 26, demais 27 em out/26) |
| Últimos 7 dias / domingo / semana a semana | ⚠️ domingo é fraco e lojas de rua fecham |
| Comissão estimada | ⚠️ fórmula do LEIAME (3% + R$ 300 se bater meta) é calculável, mas a exposição por vendedor é decisão de permissão (§10) |
| Alerta de vendedor em risco de não bater meta | ✅ (projeção linear pelo realizado vs meta restante — cálculo determinístico, não IA) |
| Comparação com outras lojas | ❌ por permissão (gerente não vê a loja vizinha) |
| Estoque, escala futura, faltas, produto | ❌ |

## Perfis adicionais possíveis (fora do escopo desta rodada)

Bianca e Lucas têm papel = vendedor com escopo = próprio código, e a base permite “quanto falta para a minha meta” e “minha comissão”. O prompt desta rodada define três perfis; sugiro manter três e registrar
o quarto como evolução opcional.

---

# 7. Arquitetura proposta

## Princípios

1. Número é do backend, texto é da IA. Métrica calculada em Python/Pandas, determinística e rastreável; a IA recebe o resultado pronto e só explica/recomenda.
2. Data de referência fixa. AS_OF = 2026-11-02 (manhã da demo) e corte de dados 2026-11-01, definidos em configuração. Nada depende do relógio da máquina → demo reproduzível.
3. Permissão no servidor. O frontend envia o perfil; o backend resolve o escopo (rede / R1 / L004) em um mapa fixo. Nenhum filtro de escopo vem do cliente.
4. KISS. Volume é pequeno (80 mil linhas, ~3 MB): carregar os CSVs em memória no startup e pré-agregar. Sem banco de dados, sem fila, sem cache distribuído.
5. Fallback obrigatório. Se a DeepSeek falhar, a resposta sai de um resumo determinístico por template — a demo nunca fica sem conteúdo.

## Backend (Python + FastAPI + Pandas)

startup
├── data/loader.py      → lê os 7 CSVs (utf-8), valida schema, converte datas, guarda em memória imutável
├── data/validation.py  → relatório de qualidade (nulos, duplicatas, órfãos, lacunas de loja-dia, dias sem atendimento)
└── precompute          → store_day, store_month, seller_month, network_month, base_ano_anterior

routes/
├── GET /api/profiles            → os 3 perfis da demo (id, nome, papel, escopo, lojas visíveis)
├── GET /api/dashboard/diretor   → payload do escopo `rede`
├── GET /api/dashboard/regional  → payload do escopo `R1`
├── GET /api/dashboard/loja      → payload do escopo `L004`
├── POST /api/insights           → { perfil, pergunta? } → texto + estrutura, via DeepSeek com fallback
└── GET /api/health              → status do processo, data de referência, hash da base

services/
├── metrics.py          → TODAS as fórmulas do LEIAME em um único lugar (fonte única de verdade)
├── profiles.py         → mapa perfil → escopo + filtros permitidos (política de acesso)
├── context.py          → monta o contexto curado (só números do escopo) para a IA
├── deepseek_client.py  → HTTP com timeout (15 s) e 1 retry; chave lida de env; nunca logada
├── insights.py         → prompt + validação de schema + validação numérica + fallback
└── fallback.py         → resumo determinístico por template

schemas/                → Pydantic: contrato estável de dashboard e de insights

Contratos (resumo). Todo payload de dashboard carrega perfil, escopo, as_of, periodo, indicadores (valores + fórmulas), comparacoes, rankings/destaques, alertas e meta_info (o que não está disponível). Todo
payload de insights carrega origem (ia | fallback), resumo, destaques_positivos[], pontos_de_atencao[], recomendacoes[] e numeros_citados[] com o número de origem.

Validação da IA (dois níveis). (a) JSON Schema/Pydantic — resposta fora do contrato é rejeitada; (b) allowlist numérica — todo número citado deve existir no contexto enviado (tolerância de arredondamento);
se não existir, rejeita e cai no fallback. Isso ataca diretamente o risco “uma IA pode inventar números” do briefing.

Segurança. Chave DeepSeek só no .env do backend (já ignorado pelo Git); CORS restrito à origem do frontend; sem escopo vindo do cliente; logs sem payload sensível; nenhum número é enviado à IA fora do escopo
do perfil.

## Frontend (Next.js + TypeScript + Tailwind + shadcn/ui + Recharts + Lucide)

- App Router, layout responsivo (mobile-first, “tela de celular” centralizada no desktop, como WhatsApp Web).
- Camada de dados: services/api.ts (fetch tipado, timeout, tratamento de erro) e types/ com o contrato espelhado do backend. Sem chave, sem chamada direta à DeepSeek no cliente.
- Componentes: ProfileSelector (Marcos/Patrícia/Diego), ChatHeader (assistente Aurora Insights + perfil ativo), MessageList + MessageBubble (horário, autor, estados), MetricCard/Sparkline (Recharts dentro do
balão), Composer (campo + envio), MondaySimulationButton, LoadingBubble (indicador de digitação) e ErrorBubble (erro com “tentar novamente”).
- Estados explícitos: carregando, sucesso, erro, vazio (sem pergunta) — exigência do prompt.
- Fluxo: trocar perfil limpa a conversa e reidrata com o histórico daquele perfil; “Simular envio de segunda-feira” dispara o digest do perfil ativo; pergunta livre chama POST /api/insights.
- Sem autenticação, sem integração real com WhatsApp/Meta, sem dados reais.

## IA (DeepSeek)

- Usada para: explicar indicadores, destacar positivo/negativo, apontar atenção, recomendar ações e responder perguntas — sempre a partir do contexto numérico já calculado.
- Prompt de sistema fixo (papel, limites, “não calcule”, “se o dado não estiver no contexto, diga que não há dado”), seguido do contexto estável (glossário + escopo) e, por último, da pergunta específica —
ordem que favorece cache de prompt.
- Falha/timeout → fallback determinístico com o mesmo contrato.

---

# 8. Estrutura de pastas recomendada

Coerente com o alvo do prompt e com o que já existe (não criei nada):

```text
aurora-insights/
├── dados/                     # existe — intocado
├── apresentacao/              # existe — slides/vídeo
├── prompts/                   # existe
│   ├── ds-code/               # registro manual das tarefas (AGENTS.md)
│   └── chats.md
├── backend/
│   ├── app/
│   │   ├── main.py            # app FastAPI, CORS, lifespan (carga da base)
│   │   ├── config.py          # AS_OF, corte de dados, caminhos, chave via env
│   │   ├── data/
│   │   │   ├── loader.py      # leitura + tipos + cache em memória
│   │   │   └── validation.py  # relatório de qualidade
│   │   ├── routes/            # dashboards.py, insights.py, health.py
│   │   ├── services/          # metrics, profiles, context, deepseek_client, insights, fallback
│   │   └── schemas/           # Pydantic: dashboard.py, insights.py, common.py
│   ├── tests/                 # testes das fórmulas e dos contratos
│   ├── requirements.txt
│   └── .env.example           # nome das variáveis, nunca a chave
├── frontend/
│   ├── app/                   # layout.tsx, page.tsx, globals.css
│   ├── components/            # chat/, metrics/, ui/ (shadcn)
│   ├── services/              # api.ts
│   ├── types/                 # contrato espelhado
│   └── public/
├── BRIEFING.md  AGENTS.md  CLAUDE.md  DIARIO.md  README.md
```

Justificativa (e o que evitei): data/ dentro de app/ separa I/O de domínio sem criar pacote extra; services/metrics.py concentra as fórmulas do LEIAME (uma única razão para mudar); profiles.py isola a
política de acesso; nada de ORM, repositório genérico, fila, Docker ou monorepo — o volume não justifica. frontend/types é duplicação explícita do contrato, preferível a codegen especulativo.

---

# 9. Plano de implementação (tarefas pequenas e independentes)

Cada tarefa = uma implementação + sua revisão no VS Code + seu commit. Nenhuma avança sem sua autorização.

| # | Tarefa | Entrega | Verificação | Commit sugerido |
| --- | --- | --- | --- | --- |
| T1 | Esqueleto do backend | `main.py`, `config.py`, `/api/health`, `requirements.txt`, `.env.example` | `uvicorn` sobe; `GET /api/health` = 200 com `as_of` | `chore: cria esqueleto do backend FastAPI` |
| T2 | Camada de dados | `data/loader.py`, `data/validation.py` + relatório de qualidade impresso | carrega os 7 CSVs; confere contagens (120/1.095/80.136/480/3.750/10.262) e órfãos = 0 | `feat: carrega e valida a base da Aurora` |
| T3 | Serviço de métricas | `services/metrics.py` + testes com valores reais conhecidos | out/26 rede = 33.866.189,59 (96,4%); L004 = 326.697,48 (103,0%); rateio de metas ±0,04 | `feat: calcula indicadores deterministicos` |
| T4 | Perfis e endpoints de dashboard | `services/profiles.py`, `routes/dashboards.py`, `schemas/dashboard.py` | 3 endpoints retornam escopo correto e recusam escopo fora do mapa | `feat: expoe dashboards por perfil` |
| T5 | Insights com DeepSeek + fallback | `services/insights.py`, `deepseek_client.py`, `context.py`, `fallback.py`, `routes/insights.py`, testes com cliente mockado | resposta válida; número inventado é rejeitado; API fora do ar → fallback | `feat: integra DeepSeek com validacao e fallback` |
| T6 | Esqueleto do frontend | Next.js + Tailwind + shadcn base, layout, `services/api.ts`, `types/` | app sobe; consome `/api/health` | `feat: cria esqueleto do frontend Next.js` |
| T7 | Interface do simulador de WhatsApp | `ChatHeader`, `ProfileSelector`, `MessageList`, `MessageBubble`, `Composer`, estados de carregamento/erro | navegação e envio funcionando com dados mockados | `feat: implementa interface do simulador de WhatsApp` |
| T8 | Integração e envio de segunda-feira | ligação com os 3 dashboards, `MondaySimulationButton`, `MetricCard` com Recharts | os 3 perfis exibem o resumo; erro simulado mostra estado de erro | `feat: integra chat aos dashboards por perfil` |
| T9 | Validação final e documentação | roteiro de teste dos 3 perfis, ajustes, atualização do `README.md` | os 3 perfis validados; README descreve execução | `docs: documenta execucao e validacao da demo` |

Ordem recomendada: T1 → T2 → T3 → T4 (backend provado por teste) → T6 → T7 (UI com mock) → T8 → T5 → T9. Alternativa: T5 antes de T6 se você preferir fechar 100% do backend primeiro (é o que a sequência de 9
etapas do prompt sugere).

---

# 10. Pontos de atenção — decisões que preciso de você

Bloqueantes para a próxima tarefa

1. P.A.: qual definição vale? Proponho usar peças ÷ vendas (LEIAME) no rótulo “P.A.” e expor peças ÷ atendimentos com outro nome. Confirma?
2. “Resumo de ontem” na segunda-feira. 01/11/2026 é domingo: as 11 lojas de rua estão fechadas e o dia é fraco. Proponho que o envio de segunda traga (a) fechamento de outubro, (b) a semana 26/10–01/11
comparada à anterior e (c) o domingo apenas como nota de rodapé. Alternativa: chamar de “resumo do fim de semana”. Qual você prefere?
3. Novembro é parcial (1 de 30 dias, 2,2% da meta). Confirma que novembro aparece sempre rotulado como parcial e nunca como “atingimento do mês”?
4. Comissão de terceiros. O briefing proíbe o vendedor de ver a comissão do colega. Para o gerente, proponho exibir atingimento por vendedor, mas não a comissão individual na demo (só a do próprio perfil).
Concordo em manter assim, ou você quer mostrar a comissão do time?
5. Chave da DeepSeek. Preciso saber se ela já existe no seu ambiente e qual modelo usar. Variáveis previstas: DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_TIMEOUT_MS. Nada será commitado — só .env.example.

Não bloqueantes, mas com risco se ficarem implícitos

6. Lojas sem base anterior (8) e L044 com 3 dias ausentes (20–22/10): trato como “sem dado” e excluo das comparações, sinalizando na interface. Ok?
