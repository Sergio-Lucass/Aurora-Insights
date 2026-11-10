# Refatoração do Backend — POO, Abstração, Polimorfismo e Tratamento de Erros

## 1. Objetivo

Realizar uma evolução arquitetural no backend Python existente, que atualmente possui uma implementação predominantemente baseada em funções, introduzindo conceitos de Programação Orientada a Objetos (POO).

A implementação deverá contemplar:

- **Abstração:** utilização de classes abstratas e contratos para definir comportamentos comuns.
- **Polimorfismo:** implementação de diferentes comportamentos por meio de interfaces ou classes abstratas compartilhadas.
- **Encapsulamento:** organização e proteção das responsabilidades e dos dados das classes.
- **Tratamento centralizado de erros:** implementação de middleware e manipuladores globais de exceções, seguindo as práticas recomendadas pelo FastAPI.

O objetivo não é apenas introduzir classes, mas melhorar a organização, a manutenção, a reutilização e a escalabilidade do código.

## 2. Etapa 1 — Análise da arquitetura existente

Antes de realizar qualquer alteração:

1. Leia integralmente o `AGENTS.md` e respeite todas as instruções estabelecidas para o agente.
2. Analise a estrutura atual do projeto.
3. Identifique as funções existentes e suas respectivas responsabilidades.
4. Identifique possíveis duplicações de código e responsabilidades que poderiam ser organizadas em classes.
5. Analise as rotas, serviços, modelos, dependências e mecanismos atuais de tratamento de erros.
6. Verifique os testes existentes e identifique quais comportamentos precisam ser preservados.

Apresente um diagnóstico da arquitetura atual, apontando onde a aplicação de POO seria realmente vantajosa.

**Importante:** não modifique nenhum arquivo nesta etapa.

## 3. Etapa 2 — Implementação da abstração

Introduza abstração nos componentes que apresentem comportamentos semelhantes ou que precisem seguir um contrato comum.

Diretrizes:

- Utilize `ABC` e `abstractmethod` quando houver necessidade de definir contratos entre classes.
- Identifique responsabilidades que possam ser representadas por classes abstratas.
- Evite criar abstrações desnecessárias.
- Mantenha as responsabilidades bem definidas.
- Utilize injeção de dependências quando isso contribuir para reduzir o acoplamento.

As classes concretas deverão implementar os comportamentos definidos pelas abstrações correspondentes.

## 4. Etapa 3 — Implementação do polimorfismo

Introduza polimorfismo onde diferentes implementações precisem executar operações semelhantes de maneiras distintas.

Diretrizes:

- Utilize herança ou interfaces baseadas em contratos quando apropriado.
- Permita que diferentes classes implementem um mesmo método com comportamentos específicos.
- Evite condicionais extensas que possam ser substituídas por comportamentos polimórficos.
- Mantenha o código aberto para extensões futuras, sem exigir alterações desnecessárias nas implementações existentes.

A implementação deve demonstrar polimorfismo real, e não apenas utilizar herança para organizar arquivos ou agrupar funções.

## 5. Etapa 4 — Tratamento centralizado de erros

Implemente um mecanismo centralizado de tratamento de exceções utilizando os recursos do FastAPI.

A implementação deverá contemplar:

- Middleware para comportamentos transversais relacionados às requisições e respostas.
- Manipuladores globais de exceções (`exception handlers`).
- Exceções personalizadas para erros específicos do domínio da aplicação, quando necessário.
- Respostas padronizadas em JSON.
- Códigos HTTP adequados para cada situação.
- Registro de erros por meio de logging.
- Tratamento de erros inesperados sem expor informações internas, caminhos locais, credenciais ou stack traces ao cliente.

Considere também:

- Erros de validação.
- Recursos não encontrados.
- Erros de regras de negócio.
- Erros inesperados do servidor.
- Falhas relacionadas ao processamento dos dados.

**Importante:** não concentre todos os tratamentos exclusivamente no middleware. Utilize os mecanismos apropriados do FastAPI, diferenciando responsabilidades entre middleware e exception handlers.

## 6. Etapa 5 — Integração com a arquitetura existente

Após implementar os conceitos anteriores:

1. Integre as novas classes aos serviços e às rotas existentes.
2. Preserve o funcionamento das funcionalidades atuais.
3. Preserve os contratos dos endpoints e os formatos de resposta, salvo quando uma alteração for indispensável e previamente justificada.
4. Mantenha a utilização do Pandas nas operações de processamento e análise de dados.
5. Evite duplicar regras de negócio.
6. Não introduza dependências externas sem necessidade.
7. Preserve a compatibilidade com a stack e as versões já utilizadas pelo projeto.

Não realize uma reescrita completa do backend.

## 7. Etapa 6 — Testes e validação

Depois da implementação:

- Execute todos os testes existentes.
- Crie testes para as novas abstrações e implementações polimórficas.
- Teste os tratamentos centralizados de exceções.
- Verifique os códigos HTTP e os formatos das respostas.
- Teste cenários de sucesso e de falha.
- Verifique se as rotas continuam funcionando.
- Identifique possíveis regressões.
- Execute as verificações de qualidade já utilizadas pelo projeto.

Não considere a implementação concluída enquanto houver falhas introduzidas pela refatoração.

## 8. Restrições e cuidados

- Não altere funcionalidades sem necessidade.
- Não remova recursos existentes.
- Não modifique o frontend.
- Não altere contratos de API sem justificativa.
- Não crie classes apenas para substituir funções.
- Não utilize herança quando composição ou funções simples forem mais adequadas.
- Não utilize `except Exception` indiscriminadamente para ocultar problemas.
- Não silencie exceções.
- Não introduza complexidade arquitetural desnecessária.
- Respeite os padrões e as convenções já estabelecidos no projeto.
- Preserve a separação de responsabilidades.

## 9. Entrega e documentação

Ao concluir, apresente:

1. Resumo da arquitetura anterior.
2. Principais problemas identificados.
3. Classes abstratas implementadas e suas responsabilidades.
4. Demonstração de onde o polimorfismo foi aplicado.
5. Explicação do funcionamento do middleware e dos exception handlers.
6. Relação dos arquivos criados, modificados ou removidos.
7. Resultado dos testes executados.
8. Possíveis melhorias futuras.

Atualize a documentação técnica necessária para refletir a nova arquitetura.

## 10. Critério de conclusão

A refatoração será considerada concluída quando:

- Os conceitos de abstração e polimorfismo estiverem efetivamente aplicados.
- O tratamento de erros estiver centralizado e organizado.
- As responsabilidades estiverem bem distribuídas.
- O código continuar funcional.
- Os testes existentes e os novos testes estiverem passando.
- A arquitetura permanecer simples, organizada e preparada para futuras evoluções.

**Orientação final:** trabalhe de maneira incremental, respeitando as etapas estabelecidas pelo projeto e as instruções do `AGENTS.md`. Antes de iniciar qualquer implementação, apresente o diagnóstico e a proposta de alterações. Aguarde aprovação antes de modificar os arquivos.