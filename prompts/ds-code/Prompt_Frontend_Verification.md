Atue como um Engenheiro de Software Frontend Sênior e Especialista em UI/UX e Segurança. Analise a estrutura e o código do meu frontend e execute as seguintes etapas de forma direta e objetiva para garantir um MVP robusto, funcional e seguro:

1. Consolidação e Conclusão do MVP (Sem perda de features):
- Mantenha 100% das funcionalidades, telas, gráficos, filtros, estilizações e regras de negócio já implementados (NÃO simplifique o visual nem remova recursos existentes do produto).
- Identifique a jornada principal do usuário e verifique apenas o que está incompleto ou desconectado para a interface rodar de ponta a ponta sem erros.
- Finalize ou corrija a integração com as rotas do backend (chamadas de API, envio de payloads e exibição dos dados nas telas/gráficos) mantendo o padrão atual do projeto.

2. Limpeza (Arquivos, Componentes e Dependências):
- Identifique exclusivamente componentes órfãos (criados mas não importados em lugar nenhum), assets/imagens sem uso, estilos mortos e códigos comentados.
- Liste pacotes/bibliotecas no package.json que não estão sendo utilizados no código e arquivos de boilerplate padrão que sobraram da criação do projeto.

3. Análise de Funcionalidade, Build e Erros:
- Verifique se há erros de tipagem (TypeScript), problemas de hidratação/SSR, loops infinitos em hooks (ex: useEffect mal configurado) ou quebras de layout.
- Garanta que todas as chamadas assíncronas e de API tenham tratamento adequado para os estados de Loading, Error e Empty State (dados vazios), evitando tela branca (crash).
- Crie ou sugira um teste rápido (ou checklist de build/lint) para garantir que o comando de build passe sem erros.

4. Auditoria de Vulnerabilidades (Client-Side):
- Faça um scan buscando falhas de segurança no frontend: chaves secretas ou variáveis de ambiente privadas expostas no bundle público, riscos de XSS (uso inseguro de HTML dinâmico), exposição de dados sensíveis no localStorage/sessionStorage ou console.log esquecidos em produção, e dependências vulneráveis.

Formato de saída esperado:
- Status do MVP: O que já está pronto, o que foi corrigido/conectado e o que falta para a interface rodar 100%.
- Para remover: Lista apenas de arquivos órfãos, componentes sem uso e pacotes desnecessários.
- Erros e Testes: Pontos que podem quebrar a tela/build e como validar o fluxo principal.
- Segurança: Vulnerabilidades encontradas no client-side (Alto, Médio, Baixo) e a correção aplicada.

OBS: Não apague nos arquivos da pasta prompt, .claude, apresentacao, dados, e os arquivos .gitignore, AGENTS.md, BRIEFING.md, CLAUDE.md, DIARIO.md e o README.md


