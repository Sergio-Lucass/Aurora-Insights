## 1. Verificação da T1 — tudo certo

| Item | Resultado |
|---|---|
| Arquivos rastreados | exatamente os 7 esperados (`config.py`, `main.py`, `routes/health.py`, 2×`__init__.py`, `requirements.txt`, `.env.example`) |
| `.venv`, `__pycache__`, `.env` no Git | 0 ocorrências |
| Árvore de trabalho antes da T2 | limpa (seu commit do diário entrou) |
| `/api/health` a partir do estado commitado | `200` com `as_of_date=2026-11-02`, `data_dir_found=true` |

Nada a corrigir na T1.

## 2. T2 implementada

**Criados**

- `backend/app/data/__init__.py`
- `backend/app/data/loader.py` — lê os 7 CSVs como texto e converte explicitamente (data, inauguracao, data_admissao, data_desligamento → data; inteiros e decimais validados um a um). Falha-fechada em: arquivo ausente, coluna faltando/extra, chave duplicada, data fora de AAAA-MM-DD, número inválido, inteiro com casas decimais, coluna obrigatória vazia. Gera content_hash dos 7 arquivos.
- `backend/app/data/validation.py` — relatório em três níveis: error (bloqueia o startup), warning, info. Exporta validate_aurora_data, ensure_valid e um modo executável.

**Modificados**

- `backend/app/main.py` — lifespan: carrega → valida → ensure_valid → guarda em app.state. Se a base falhar, o processo não sobe. Versão 0.2.0.
- `backend/app/routes/health.py` — passou a reportar data_loaded, data_hash, row_counts e o resumo da validação.
- `backend/requirements.txt` — pandas>=2.2,<3.0.
- `prompts/ds-code/2026-11-09.md` — registro do pedido (a data virou 09/11).

### Decisões

1. Contrato de contagem (EXPECTED_ROWS): 120/1095/1101/80136/480/3750/10262 verificados no startup. Se alguém trocar a base por outro conjunto, ele falha em vez de servir números de outra base.
2. Tudo lido como texto e convertido explicitamente. Deixar o pandas inferir é como um dado inválido vira valor plausível silenciosamente.
3. **error × info bem separados.** Referência quebrada ou dado posterior ao corte = error. “5731 dias sem venda”, “8 lojas sem base anterior”, “120 gerentes sem meta” = info, porque são características reais da base e vão alimentar o meta_info dos payloads.
4. Nenhuma métrica ainda. Ticket, P.A., conversão e atingimento são T3 — a T2 só garante que a base está íntegra.

### Testes executados

`python -m app.data.validation`:

```text
hash: 764cecbb43850f1e
lojas 120 | vendedores 1095 | usuarios 1101 | vendas 80136
metas_loja 480 | metas_vendedor 3750 | ano_anterior 10262
erros: 0 | avisos: 0 | observacoes: 7
```

As 7 observações batem exatamente com a inspeção manual da rodada de análise: 93 dias (01/08→01/01); 109 lojas com 93 dias, 10 com 79, 1 com 76 (L044); 5731 dias de escala sem venda; 872 dias sem atendimento; 120 gerentes sem meta; 8 lojas sem base anterior (L020, L035, L051, L061, L063, L067, L076, L077); ano anterior sem atendimentos.

### Caminhos de falha (todos levantaram erro com arquivo e coluna no nome)

| Cenário | Resultado |
|---|---|
| diretório da base inexistente | `DataLoadError` |
| coluna faltando | `lojas.csv: colunas divergentes (faltando nome)` |
| chave duplicada | `lojas.csv: 1 chave(s) duplicada(s) em (loja_id)` |
| data em formato errado | `lojas.csv: coluna 'inauguracao' não é data AAAA-MM-DD válida` |
| inteiro com decimal | `metas_vendedor.csv: coluna 'dias_escalados' deveria conter apenas inteiros` |
| `ensure_valid` com erro | bloqueia o startup; aceita relatório só com `info` |

Tipos conferidos: vendas.data = datetime64[ns], valor_vendido = float64, vendas/pecas/atendimentos = int64, data_desligamento = datetime64 com 1051 nulos.

### GET /api/health com a base carregada

```json
{
```

Custo no startup: 319 ms (carga 280 ms + validação 39 ms), medido uma vez.

### Problemas encontrados e corrigidos

- Bloco duplicado que eu mesmo introduzi em _describe_known_characteristics (uma atribuição inválida de managers_without_goal antes do cálculo correto). Removido antes de qualquer execução.
- Mensagem confusa último mês completo: anterior a 2026-11 → agora calcula e imprime 2026-10.
- Fim de linha: git config core.autocrlf=true, então os arquivos gravados em CRLF são normalizados para LF no commit — o diff ficou limpo (25/4 e 26/5 linhas), sem reformatação do arquivo inteiro.

Nenhuma operação de Git foi executada. Alterações pendentes: M backend/app/main.py, M backend/app/routes/health.py, M backend/requirements.txt, ?? backend/app/data/, ?? prompts/ds-code/2026-11-09.md.

### Commit sugerido

```bash
git add backend prompts/ds-code/2026-11-09.md
git commit -m "feat: carrega e valida a base da Aurora no startup" -m "Le os sete CSVs como texto, converte tipos explicitamente e falha fechado em arquivo ausente, coluna divergente, chave duplicada ou
valor invalido. Valida referencias, rateio de metas e vigencia de admissao/desligamento; registra as caracteristicas conhecidas da base (dias sem venda, lojas sem base anterior, gerentes sem meta). O health
check passa a reportar hash, contagens e resumo da validacao."
```

Próximo passo, aguardando sua revisão: T3 — serviço de métricas com as fórmulas do LEIAME em um único lugar e testes contra valores conhecidos (out/26 rede = R$ 33.866.189,59 e 96,4%; L004 = R$ 326.697,48 e 103,0%).