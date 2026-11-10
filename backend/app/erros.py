"""Catálogo único das exceções de domínio da aplicação.

Por que este módulo existe
--------------------------
Antes desta refatoração, cada erro era uma exceção solta, criada no módulo que
a levantava (``ErroDeCarga`` no loader, ``PerfilDesconhecido`` nos perfis,
``ErroDeepSeek`` no cliente de IA), e cada rota traduzia "exceção -> HTTP" com o
seu próprio ``try/except``. Isso duplicava a política de status em duas rotas e
fazia um erro inesperado chegar ao cliente como stack trace.

Aqui ficam, em um só lugar:

- ``ErroDeAplicacao``: base de todo erro **previsto**. Carrega um ``codigo``
  estável (consumível pelo frontend) e o ``status_http`` correspondente;
- as famílias de erro por natureza: requisição inválida (4xx do cliente), não
  encontrado (404), dados indisponíveis (503) e falha de IA (502/503);
- os erros que são compartilhados por mais de um módulo
  (``PerfilDesconhecido``, ``EscopoInvalido``, ``MesForaDaBase``).

O que **não** fica aqui: erros que pertencem a um módulo específico
(``ErroDeCarga`` no loader, ``ErroDeValidacao`` na validação, ``ErroDeepSeek`` no
cliente HTTP). Eles continuam no seu módulo de origem e apenas herdam de
``ErroDeAplicacao``, para que o handler global os reconheça sem que este arquivo
precise importá-los (o que criaria import circular).

Contrato de compatibilidade
---------------------------
As exceções antigas eram subclasses de ``ValueError``/``RuntimeError`` e os
testes existentes dependem disso em alguns pontos (por exemplo
``pytest.raises(ValueError)`` para mês fora da base). Por isso as classes usam
**herança múltipla**: continuam sendo ``ValueError`` e passam a ser
``ErroDeAplicacao``. Nenhum ``except`` antigo deixa de funcionar.
"""

from __future__ import annotations


class ErroDeAplicacao(Exception):
    """Base de todo erro previsto pela aplicação.

    Atributos de classe (não de instância) porque são propriedades do **tipo**
    de erro, não do caso concreto: qualquer ``PerfilDesconhecido`` é 404.

    - ``codigo``: identificador estável em maiúsculas. O frontend pode testar
      esse valor sem depender do texto da mensagem.
    - ``status_http``: status devolvido pelo handler global. Fica na exceção
      para que um novo erro de domínio não exija editar o handler (aberto para
      extensão, fechado para modificação).
    """

    codigo: str = "ERRO_INTERNO"
    status_http: int = 500

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)
        # Guardado como atributo para o handler não depender do parsing de
        # `args` e para deixar explícito que esta é a mensagem pública.
        self.mensagem = mensagem


class ErroDeRequisicao(ErroDeAplicacao):
    """Pedido inválido por culpa do cliente (400)."""

    codigo = "REQUISICAO_INVALIDA"
    status_http = 400


class MesForaDaBase(ErroDeRequisicao, ValueError):
    """Mês pedido não existe na base de metas.

    Não devolvemos zero: fora da base não há meta nem venda, e zero seria um
    número falso. A recusa é a resposta correta.
    """

    codigo = "MES_FORA_DA_BASE"


class NaoEncontrado(ErroDeAplicacao):
    """Recurso pedido não existe no escopo desta demo (404)."""

    codigo = "NAO_ENCONTRADO"
    status_http = 404


class PerfilDesconhecido(NaoEncontrado, ValueError):
    """Identificador de perfil fora do mapa da demo."""

    codigo = "PERFIL_DESCONHECIDO"


class EscopoInvalido(NaoEncontrado, ValueError):
    """O escopo cadastrado não pôde ser convertido em lojas.

    Mantido como 404 para preservar o contrato já publicado na T4 (a rota
    responde 404 quando o perfil existe mas o escopo não resolve). Na prática
    ele só é alcançável com a base inconsistente, o que a validação de startup
    já barra.
    """

    codigo = "ESCOPO_INVALIDO"


class ErroDeDados(ErroDeAplicacao):
    """A base não está disponível ou não é confiável (503)."""

    codigo = "DADOS_INDISPONIVEIS"
    status_http = 503


class ErroDeIA(ErroDeAplicacao):
    """Falha ao obter ou aceitar a resposta do provedor de IA (503)."""

    codigo = "IA_INDISPONIVEL"
    status_http = 503


class RespostaDeIARejeitada(ErroDeIA):
    """A IA respondeu algo que não passou nas barreiras de validação (502).

    Não é erro do cliente nem indisponibilidade do serviço: é uma resposta
    semanticamente inválida (número inventado, referência inexistente, formato
    fora do contrato). O código 502 é o mais próximo de "o upstream respondeu
    mal", e a camada de insights converte isso em fallback determinístico.
    """

    codigo = "RESPOSTA_DA_IA_REJEITADA"
    status_http = 502
