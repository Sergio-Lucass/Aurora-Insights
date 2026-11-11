# Diário

Uma entrada por dia, com as suas palavras: o que você tentou, o que decidiu e por quê, o que deu errado
e o que aprendeu. Errar faz parte; o que conta é o que você fez com o erro.

## 2026-11-08

- **Tentei:** Hoje, pesquisei sobre as stacks e suas implementações. Analisei uma stack que já havia utilizado anteriormente, envolvendo .NET 10 e C#, mas, após algumas pesquisas, percebi que seria mais adequado utilizar Python, pois possui um ecossistema robusto para análise de dados, com bibliotecas como Pandas, além da agilidade proporcionada pelo FastAPI.

- **Decidi, e por quê:** Decidi documentar e começar a utilizar essas tecnologias, pois, de acordo com minhas pesquisas registradas no chats.md, elas são as mais recomendadas para a realização do Desafio 2.

- **Deu errado:** Durante a preparação do ambiente, percebi que o FastAPI não estava instalado. Resolvi esse problema criando um ambiente virtual (venv) dentro da pasta backend/. Também indiquei um caminho de arquivo que não existia, pois o prompt estava localizado em prompts/ds-code/, e não na raiz do projeto. Além disso, é esperado que outros erros apareçam durante as próximas etapas.

- **Aprendi:** Aprendi como estruturar a base do backend utilizando o FastAPI e implementar um health check para verificar o funcionamento da aplicação. Também compreendi que inspecionar os arquivos CSV antes de escrever o código permite identificar divergências que poderiam gerar resultados incorretos. Um exemplo foi perceber que 01/11/2026 caiu em um domingo, com 11 lojas de rua fechadas, o que comprometeria uma análise simples baseada apenas nos dados do dia anterior.

## 2026-11-09

- **Tentei:** Hoje, revisei a implementação da T1 e realizei alguns testes básicos, solicitando à IA que verificasse a estrutura inicial do backend. A T1 estava funcionando corretamente, sem necessidade de alterações. Em seguida, implementei a leitura dos sete arquivos CSV utilizando a biblioteca Pandas, com conversão explícita dos tipos de dados e validações para garantir a integridade das informações.

- **Decidi, e por quê:** Decidi revisar a T1 antes de avançar, pois gostaria de ter certeza de que a estrutura inicial estava funcionando corretamente. Depois, avancei para a T2, estabelecendo validações para impedir que o sistema fosse iniciado caso fossem encontrados erros que comprometessem a integridade da base de dados.

- **Deu errado:** Não foram encontrados problemas nos dados: a validação terminou com 0 erros e 0 avisos, além de 7 observações sobre características da base. Para verificar o comportamento do sistema diante de situações inválidas, testei seis cenários: diretório inexistente, coluna faltando, chave duplicada, data fora do formato esperado, número inteiro com casas decimais e relatório de validação com erros. Em todos os casos, o sistema bloqueou a inicialização corretamente.

- **Aprendi:** Aprendi a importância de realizar conversões explícitas dos dados, evitando que o Pandas interprete informações inválidas como valores plausíveis. Também compreendi algumas características importantes da base: existem 5.731 dias de escala sem venda, que devem ser considerados na análise de conversão; 872 dias sem atendimento, nos quais não existe base de cálculo para essa métrica; e 8 lojas sem histórico do ano anterior, fazendo com que a comparação anual seja possível apenas para as outras 112 lojas.

## 2026-11-10

- Estou fazendo anotações, amanhã farei o diario do dia 10/11/2026.