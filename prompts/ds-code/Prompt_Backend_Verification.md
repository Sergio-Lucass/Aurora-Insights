Atue como um Engenheiro de Software Backend Sênior e Especialista em Segurança. Analise a estrutura e o código do meu backend e execute as seguintes etapas de forma direta e objetiva para garantir um MVP robusto, funcional e seguro:

1. Consolidação e Conclusão do MVP (Sem perda de features):
- Mantenha 100% das funcionalidades, regras de negócio, modelos de dados, processamentos e integrações já implementados (NÃO simplifique nem remova recursos existentes do produto).
- Identifique o fluxo principal e verifique apenas o que está incompleto ou desconectado para o backend rodar de ponta a ponta sem erros.
- Finalize ou corrija rotas, serviços, validações de schema e integrações essenciais que estejam pendentes, mantendo o padrão de arquitetura atual do projeto.

2. Limpeza (Arquivos e Dependências):
- Identifique exclusivamente arquivos órfãos (que não são importados nem utilizados em lugar nenhum), códigos comentados, rotas inativas/duplicadas, pacotes/bibliotecas instalados que não estão sendo utilizados no código (dead code) ou arquivos temporários/de cache/log que não deveriam estar no repositório.

3. Análise de Funcionalidade e Erros:
- Verifique o fluxo principal das rotas, serviços, leitura/processamento de dados e integrações externas.
- Aponte possíveis quebras de lógica, variáveis não tratadas, tipagens incorretas e falta de blocos try/except (ou try/catch).
- Crie testes automatizados básicos para validar se as rotas principais respondem sem erros e retornam os status HTTP adequados (200/400/422/500).

4. Auditoria de Vulnerabilidades:
- Faça um scan no código buscando falhas de segurança comuns: chaves de API ou senhas expostas (.env hardcoded), falta de validação/sanitização de dados de entrada, riscos de Injeção, configuração excessivamente permissiva de CORS, rotas sem proteção adequada e dependências vulneráveis.

Formato de saída esperado:
- Status do MVP: O que já está pronto, o que foi corrigido/implementado e o que ainda falta para rodar 100%.
- Para remover: Lista apenas de arquivos órfãos e pacotes realmente não utilizados.
- Erros e Testes: Pontos que podem gerar crash e o código de teste rápido para validar o fluxo principal.
- Segurança: Vulnerabilidades encontradas (classificadas por risco: Alto, Médio, Baixo) e a correção aplicada.

OBS: Não apague nos arquivos da pasta prompt, .claude, apresentacao, dados, e os arquivos .gitignore, AGENTS.md, BRIEFING.md, CLAUDE.md, DIARIO.md e o README.md