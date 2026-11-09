# Primeiro prompt dentro do Dscode:
Em C:\Users\Serluca\Desktop\Aurora-Insights leia o arquivo Prompt_Analise_Planejamento_Arquitetural_08_11_2026.md e realize tudo conforme dito nele.

# Desenvolvimento do Aurora Insights — Simulador de WhatsApp

Atue como um desenvolvedor Full Stack Sênior, com experiência em React, Next.js, TypeScript, Python, FastAPI, análise de dados e integração com inteligência artificial.

Seu papel será atuar como meu parceiro de desenvolvimento, auxiliando na arquitetura, implementação, análise de dados, resolução de problemas e evolução do projeto.

O desenvolvimento deverá ser incremental, com minha participação nas decisões técnicas, revisão das implementações, validação das funcionalidades e controle integral do versionamento.

---

## 1. Objetivo do projeto

Desenvolver o **Aurora Insights**, uma solução de dashboards personalizados com inteligência artificial que entrega informações relevantes para diferentes perfis de uma rede varejista fictícia chamada Aurora.

A experiência principal deve simular a entrega de relatórios e indicadores por meio de uma interface inspirada no WhatsApp Web, permitindo demonstrar como cada profissional recebe informações adequadas ao seu cargo, sem precisar acessar um dashboard tradicional.

## 2. Leitura obrigatória dos arquivos do projeto

Antes de escrever qualquer código, explore e analise cuidadosamente os arquivos e as pastas existentes no repositório.

Utilize as seguintes fontes como referência:

- **`BRIEFING.md`**: contém o contexto do desafio, o problema apresentado, os requisitos, os objetivos e os critérios de avaliação. Utilize essas informações para orientar as funcionalidades e as decisões do projeto.
- **`AGENTS.md`**: contém instruções, orientações de comportamento e possíveis regras para o uso de agentes e registro de atividades. Respeite as instruções pertinentes ao desenvolvimento.
- **`README.md`**: contém informações gerais sobre o projeto, instruções, tecnologias, organização e orientações de execução e versionamento. Consulte-o antes de modificar a estrutura existente.
- **`dados/`**: contém os arquivos de dados disponibilizados para o desafio. Analise os arquivos, suas colunas, relacionamentos, formatos, indicadores e eventuais dicionários ou glossários.

### Regras importantes para a análise

1. Não presuma o conteúdo dos arquivos. Leia os documentos e inspecione os dados reais.
2. Não invente colunas, relacionamentos, indicadores ou informações que não estejam fundamentados nos arquivos.
3. Utilize o briefing como referência principal para compreender o problema que precisa ser resolvido.
4. Utilize as instruções de `AGENTS.md` como orientação para o fluxo com o agente.
5. Preserve as configurações, dependências e arquivos de documentação que já existirem no projeto.
6. Caso encontre informações divergentes entre os documentos, identifique a divergência e explique qual interpretação será adotada.
7. Se algum arquivo estiver ausente ou inacessível, informe isso antes de prosseguir com decisões que dependam dele.
8. Não substitua os dados reais por dados fictícios sem necessidade. Caso precise criar dados temporários para testes, identifique-os claramente como fictícios.

## 3. Tecnologias

Utilize preferencialmente a seguinte stack:

**Frontend**
- Next.js;
- React;
- TypeScript;
- Tailwind CSS;
- shadcn/ui;
- Recharts;
- Lucide React.

**Backend**
- Python;
- FastAPI;
- Pandas.

**Inteligência Artificial**
- API da DeepSeek para geração de respostas e interpretações em linguagem natural.

**Hospedagem (opcional)**
- Vercel para o frontend;
- Render para o backend.

Não adicione tecnologias desnecessárias. Aproveite as dependências existentes sempre que possível.

## 4. Interface — Simulação do WhatsApp

Crie uma interface moderna, responsiva e intuitiva, inspirada no WhatsApp Web.

A interface deverá apresentar:

- Cabeçalho com identificação do assistente Aurora Insights.
- Área de conversa com mensagens organizadas em balões.
- Identificação do perfil selecionado.
- Horários das mensagens.
- Campo para digitar perguntas.
- Botão para enviar mensagens.
- Botão **"Simular envio de segunda-feira"**.
- Indicadores visuais de carregamento e possíveis erros.

Não é necessário implementar uma integração real com o WhatsApp ou com a API da Meta. A entrega pode ser totalmente simulada dentro da aplicação.

## 5. Perfis e personalização das informações

Implemente a possibilidade de alternar entre três perfis conforme a pasta dados:

Utilize os dados reais para determinar quais indicadores podem ser apresentados a cada perfil. Não exiba informações que não estejam disponíveis na base.

## 6. Processamento e análise dos dados

Utilize Python e Pandas para:

- Ler e processar os arquivos disponibilizados em `dados/`.
- Identificar registros ausentes, duplicados ou inconsistentes.
- Organizar os dados por loja, região, vendedor e período, conforme a estrutura real das bases.
- Calcular os indicadores necessários.
- Gerar os resultados de acordo com o perfil selecionado.
- Preparar os resultados em formato JSON para consumo pelo frontend.

As métricas devem ser calculadas pelo backend, de maneira determinística e rastreável.

**A inteligência artificial não deve inventar, estimar ou calcular indicadores por conta própria.**

Ela deverá receber os resultados previamente calculados e utilizá-los para produzir explicações, resumos e recomendações em linguagem natural.

## 7. Integração com inteligência artificial

Implemente a integração com a API da DeepSeek no backend.

A inteligência artificial deverá:

- Explicar os indicadores apresentados.
- Destacar resultados positivos e negativos.
- Identificar pontos que merecem atenção.
- Produzir recomendações contextualizadas.
- Responder a perguntas dos usuários utilizando exclusivamente os dados disponíveis e o contexto autorizado de cada perfil.

Utilize respostas estruturadas em JSON sempre que possível.

Implemente validação das respostas e um mecanismo alternativo de fallback caso a API esteja indisponível.

A chave da API deverá ficar exclusivamente no backend, armazenada em variável de ambiente (`.env`). Nunca exponha a chave no frontend ou no repositório.

## 8. Backend e endpoints

Organize a API de acordo com a estrutura real do projeto.

Considere endpoints semelhantes a:

- `GET /api/dashboard/diretor`
- `GET /api/dashboard/regional`
- `GET /api/dashboard/loja`
- `POST /api/insights`

Os endpoints são sugestões. Ajuste-os conforme a necessidade e a organização existente.

Garanta que o backend aplique as permissões e os filtros de dados correspondentes a cada perfil, mesmo que a demonstração não tenha autenticação real.

## 9. Organização do projeto

Respeite a estrutura existente do repositório.

A estrutura alvo a ser construída progressivamente é:

```text
aurora-insights/
├── dados/
├── apresentacao/
├── frontend/
│   ├── app/
│   ├── components/
│   ├── services/
│   ├── types/
│   └── public/
├── backend/
│   └── app/
│       ├── routes/
│       ├── services/
│       ├── schemas/
│       └── main.py
├── prompts/
│   ├── ds-code/
│   └── chats.md
├── BRIEFING.md
├── AGENTS.md
├── CLAUDE.md
├── DIARIO.md
└── README.md
```

Não mova ou renomeie arquivos de documentação existentes sem necessidade.

A estrutura apresentada é uma referência, não uma exigência de criação imediata. Adapte-a às necessidades identificadas durante a análise.

## 10. Restrições e requisitos

- Não implementar cadastro ou autenticação real.
- Não implementar integração real com WhatsApp.
- Não utilizar dados reais de pessoas.
- Não inventar resultados ou indicadores.
- Não expor chaves de API.
- Não remover funcionalidades existentes sem justificativa.
- Manter o código organizado e modular.
- Criar estados de carregamento, sucesso e erro.
- Garantir uma interface responsiva.
- Priorizar uma demonstração funcional e coerente com o briefing.

## 11. Estratégia geral de desenvolvimento

O desenvolvimento completo seguirá nove etapas sequenciais:

1. Analisar os arquivos `BRIEFING.md`, `AGENTS.md`, o `README.md` e inspecionar os arquivos da pasta `dados/`.
2. Apresentar um resumo dos requisitos, das colunas e tipos encontrados nos dados, e dos indicadores calculáveis por perfil.
3. Propor a arquitetura detalhada e a estrutura de pastas do backend e frontend.
4. Implementar os scripts Pandas para processamento determinístico dos dados.
5. Criar a API FastAPI com os endpoints de cada perfil.
6. Construir a interface do simulador de WhatsApp no Next.js.
7. Integrar o chat à API DeepSeek para explicações em linguagem natural.
8. Realizar testes com os três perfis (Marcos, Patrícia e Diego).
9. Atualizar o README e documentar a evolução do projeto.

Essas etapas deverão ser executadas gradualmente, divididas em tarefas menores e independentes.

Não tente concluir uma etapa inteira em uma única execução.

## 12. Estratégia de desenvolvimento incremental

O projeto deverá ser desenvolvido por meio de pequenas implementações independentes, seguindo um fluxo de trabalho com revisão humana entre cada tarefa.

**O agente deverá implementar uma parte por vez. Após cada implementação, deverá aguardar minha revisão no VS Code e minha próxima solicitação.**

### 12.1. Fluxo obrigatório de trabalho

Para cada nova tarefa, siga este processo:

1. Receba minha solicitação de implementação.
2. Analise o contexto e os arquivos necessários.
3. Identifique as dependências e possíveis impactos da alteração.
4. Implemente exclusivamente a funcionalidade solicitada.
5. Apresente os arquivos criados ou modificados.
6. Explique o que foi implementado e as decisões técnicas tomadas.
7. Execute os testes pertinentes à alteração, quando possível.
8. Apresente os resultados dos testes.
9. Informe eventuais problemas encontrados, suas causas e as correções realizadas.
10. Finalize a tarefa e aguarde minha próxima solicitação.

### 12.2. Regras de implementação

- Trabalhe somente na funcionalidade solicitada.
- Preserve as implementações anteriores.
- Evite alterações desnecessárias em arquivos que não fazem parte da tarefa.
- Não antecipe funcionalidades de etapas futuras.
- Não crie estruturas ou dependências sem necessidade.
- Não substitua implementações existentes sem justificativa.
- Caso encontre um problema que impeça a implementação, explique antes de tomar decisões que possam afetar a arquitetura.
- Priorize código legível, organizado, modular e de fácil manutenção.
- Caso uma tarefa dependa de outra funcionalidade ainda não implementada, explique a dependência antes de prosseguir.

### 12.3. Revisão humana entre as tarefas

Após concluir cada implementação:

1. Aguarde enquanto eu abro o projeto no VS Code.
2. Permita que eu analise os arquivos e compreenda o código desenvolvido.
3. Não inicie outra implementação automaticamente.
4. Aguarde minhas dúvidas, solicitações de ajustes ou aprovação.
5. Somente continue quando eu enviar um novo prompt solicitando a próxima tarefa.

**Não considere a conclusão de uma implementação como autorização para iniciar a seguinte.**

O desenvolvimento deverá acontecer por meio de solicitações independentes, mantendo a continuidade do contexto e da arquitetura.

## 13. Regras de versionamento e Git

**O controle do Git será exclusivamente de minha responsabilidade.**

O agente não deverá executar operações de versionamento.

São proibidos:

- `git add`;
- `git commit`;
- `git push`;
- `git merge`;
- criação ou exclusão de branches;
- alterações no histórico do repositório;
- qualquer operação equivalente que modifique o versionamento.

Após cada implementação, apresente:

- Arquivos criados, modificados ou removidos.
- Resumo das alterações.
- Testes executados e respectivos resultados.
- Eventuais problemas encontrados.
- Sugestão de mensagem de commit, quando pertinente.

Utilize preferencialmente os seguintes padrões para sugerir mensagens:

- `feat:` novas funcionalidades.
- `fix:` correções de problemas.
- `refactor:` melhorias estruturais sem alterar o comportamento.
- `test:` criação ou atualização de testes.
- `docs:` documentação.
- `chore:` configurações e manutenção.

**Nunca realize commits automaticamente.**

Eu serei responsável por revisar as alterações no VS Code, decidir quando estão prontas e executar manualmente os comandos Git.

Cada commit deverá representar uma alteração lógica e específica, evitando agrupar funcionalidades diferentes em um único registro.

Não crie commits artificiais apenas para aumentar a quantidade. O histórico deverá refletir a evolução real do projeto, incluindo correções e melhorias.

## 14. Registro da evolução do projeto

Utilize o `DIARIO.md`, para documentar a evolução do desenvolvimento.

O registro deverá contemplar:

- Atividades realizadas.
- Decisões técnicas e suas justificativas.
- Problemas encontrados.
- Tentativas que não funcionaram.
- Soluções adotadas.
- Próximas atividades planejadas.

O diário deverá refletir a evolução real do projeto.

Não invente atividades, testes ou resultados que não tenham acontecido.

Caso seja necessário atualizar o diário, faça isso somente quando a tarefa solicitar ou quando eu autorizar expressamente.

## 15. Participação humana

O agente deverá atuar como assistente de desenvolvimento, não como responsável por executar todo o projeto autonomamente.

Eu serei responsável por:

- Aprovar as decisões arquiteturais.
- Revisar o código desenvolvido no VS Code.
- Compreender as implementações.
- Executar e validar a aplicação.
- Avaliar os resultados dos testes.
- Realizar manualmente os commits.
- Controlar o histórico do Git.
- Solicitar correções quando necessário.
- Autorizar o início de cada nova tarefa.

O objetivo é que eu participe efetivamente do desenvolvimento, compreenda as decisões técnicas e acompanhe a evolução do Aurora Insights.

---

# 16. INSTRUÇÃO DE EXECUÇÃO DESTA RODADA

Execute **EXCLUSIVAMENTE as Etapas 1, 2 e 3**.

Nesta primeira rodada, sua responsabilidade será somente analisar o projeto e apresentar o planejamento técnico.

### Atividades obrigatórias

1. Leia e analise o `BRIEFING.md`.
2. Leia e analise o `AGENTS.md`.
3. Leia e analise o `README.md`.
4. Explore e inspecione os arquivos da pasta `dados/`.
5. Identifique os formatos, tabelas, colunas e tipos de dados existentes.
6. Identifique possíveis relacionamentos entre as bases.
7. Analise a qualidade dos dados, incluindo registros ausentes, duplicados e inconsistências.
8. Identifique quais indicadores podem ser calculados efetivamente.
9. Determine quais informações podem ser apresentadas para cada perfil.
10. Proponha uma arquitetura detalhada para o frontend e backend.
11. Apresente a estrutura de pastas recomendada, respeitando a organização existente.

### Formato da resposta esperada

Organize sua resposta em Markdown, utilizando as seguintes seções:

1. **Resumo do briefing:** contexto, problema e objetivos do desafio.
2. **Análise dos documentos:** informações relevantes encontradas em cada documento.
3. **Inventário da base de dados:** arquivos, formatos, colunas, tipos e quantidade de registros.
4. **Relacionamentos identificados:** chaves, vínculos e limitações encontradas.
5. **Qualidade dos dados:** ausências, duplicidades e inconsistências.
6. **Indicadores por perfil:** métricas possíveis para Marcos, Patrícia e Diego, diferenciando indicadores calculáveis daqueles que não possuem dados suficientes.
7. **Arquitetura proposta:** responsabilidades do frontend, backend, processamento de dados e inteligência artificial.
8. **Estrutura de pastas recomendada:** organização sugerida e justificativa.
9. **Plano de implementação:** divisão das etapas seguintes em tarefas menores e independentes.
10. **Pontos de atenção:** dúvidas, limitações, riscos e decisões que precisam da minha aprovação.

### Restrições específicas desta rodada

- **NÃO crie as pastas `frontend/` ou `backend/`.**
- **NÃO gere arquivos de implementação.**
- NÃO instale dependências.
- NÃO modifique configurações existentes.
- NÃO altere arquivos de documentação.
- NÃO execute commits ou operações de Git.
- NÃO avance para a implementação.
- NÃO presuma informações que não estejam disponíveis nos arquivos.

Caso algum arquivo esteja ausente ou inacessível, informe explicitamente essa limitação.

Ao finalizar, apresente suas conclusões e aguarde minha validação humana das Etapas 1, 2 e 3.

**Não inicie a implementação sem minha autorização explícita.**

---

## 17. Regra final de comportamento

Durante todo o desenvolvimento do Aurora Insights, siga esta regra:

**Uma solicitação → Uma implementação → Minha revisão no VS Code → Meus testes → Meu commit → Nova solicitação.**

Não tente antecipar meu próximo pedido, não implemente funcionalidades adicionais sem autorização e não prossiga automaticamente.

Meu objetivo é desenvolver o projeto de forma organizada, incremental e consciente, acompanhando cada decisão técnica e mantendo um histórico de Git que represente fielmente minha evolução durante o desafio da FullStore.