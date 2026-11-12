"""Orquestração dos insights: IA quando possível, determinístico sempre.

Este módulo deixou de conter a lógica das duas formas de gerar texto. Ele agora
só orquestra, e a decisão de "quem responde" é polimórfica:

1. monta o painel do perfil (números já calculados pelo backend);
2. monta o contexto curado que a IA pode ver;
3. escolhe o provedor:
   - ``ProvedorIA`` quando há chave configurada ou cliente injetado;
   - nenhum provedor de IA quando não há chave (só o determinístico responde);
4. executa ``provedor.gerar(...)`` — o mesmo método para os dois provedores;
5. se a IA falhar de qualquer forma prevista (**serviço fora** ou **resposta
   rejeitada** pelas barreiras), executa o ``ProvedorDeterministico``, que tem o
   mesmo contrato e devolve o mesmo formato;
6. devolve um único payload, sempre com ``origem`` explícita.

A IA não calcula nada. Ela só transforma o contexto em texto; o backend continua
sendo a fonte única dos indicadores.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Final

from app.config import configuracao
from app.data.loader import DadosAurora
from app.erros import RespostaDeIARejeitada
from app.limites import MAXIMO_POR_MINUTO
from app.services import contexto, paineis, provedores
from app.services.deepseek_client import (
    ClienteDeIA,
    ClienteDeepSeek,
    ErroDeepSeek,
)
from app.services.perfis import Perfil

# Reexportados para não quebrar quem importava daqui: o prompt de sistema e o
# contrato do cliente de IA nasceram neste módulo e mudaram de casa.
from app.services.provedores import (  # noqa: F401
    SISTEMA,
    ProvedorDeInsights,
    ResultadoInsights,
)

__all__ = ["SISTEMA", "ClienteDeIA", "gerar_insights"]

# Mensagens de degradação. São contrato de resposta: a interface mostra o
# `aviso` ao usuário, então o texto é estável e testável.
AVISO_SEM_CHAVE: Final[str] = (
    "Chave da DeepSeek não configurada; usando resumo determinístico."
)
AVISO_IA_INDISPONIVEL: Final[str] = (
    "IA indisponível: {erro}. Usando resumo determinístico."
)
AVISO_RESPOSTA_REJEITADA: Final[str] = "{motivo}; usando resumo determinístico."
AVISO_LIMITE_ATINGIDO: Final[str] = (
    f"Limite de {MAXIMO_POR_MINUTO} insights por minuto atingido; "
    "usando resumo determinístico."
)


def gerar_insights(
    dados: DadosAurora,
    perfil: Perfil,
    *,
    mes: str,
    pergunta: str | None,
    data_limite: date,
    data_referencia: date,
    cliente: ClienteDeIA | None = None,
    permitir_ia: bool = True,
) -> dict[str, Any]:
    """Gera o resumo do perfil, usando IA quando possível e fallback sempre."""
    painel = paineis.montar_painel(
        dados,
        perfil,
        mes=mes,
        data_limite=data_limite,
        data_referencia=data_referencia,
    )
    contexto_ia = contexto.montar_contexto(painel)

    # O provedor determinístico é construído sempre: ele é o fallback e também o
    # único caminho quando não há chave.
    deterministico = provedores.ProvedorDeterministico(painel)

    provedor_ia = _provedor_de_ia(cliente)
    if provedor_ia is None:
        return _resposta(
            perfil,
            deterministico.gerar(contexto_ia, pergunta),
            AVISO_SEM_CHAVE,
        )

    if not permitir_ia:
        # A cota da origem acabou: a IA não é chamada e os mesmos números são
        # respondidos pelo caminho determinístico. Nada de crédito é gasto.
        return _resposta(
            perfil,
            deterministico.gerar(contexto_ia, pergunta),
            AVISO_LIMITE_ATINGIDO,
        )

    try:
        resultado = provedor_ia.gerar(contexto_ia, pergunta)
    except ErroDeepSeek as erro:
        # Serviço fora, timeout, chave inválida: a demo não pode ficar sem texto.
        return _resposta(
            perfil,
            deterministico.gerar(contexto_ia, pergunta),
            AVISO_IA_INDISPONIVEL.format(erro=erro),
        )
    except RespostaDeIARejeitada as erro:
        # A IA respondeu, mas a resposta não passou nas barreiras.
        return _resposta(
            perfil,
            deterministico.gerar(contexto_ia, pergunta),
            AVISO_RESPOSTA_REJEITADA.format(motivo=erro.mensagem),
        )

    return _resposta(perfil, resultado, None)


def _provedor_de_ia(cliente: ClienteDeIA | None) -> ProvedorDeInsights | None:
    """Decide se há IA disponível e devolve o provedor correspondente.

    A ordem é: cliente injetado (testes) > chave no ambiente > nenhum. Devolver
    ``None`` não é erro: significa "só o determinístico", que é um estado válido
    e explícito (a resposta sai com ``origem="fallback"`` e um aviso).
    """
    if cliente is not None:
        return provedores.ProvedorIA(cliente)

    if not configuracao.chave_deepseek:
        return None

    return provedores.ProvedorIA(
        ClienteDeepSeek(
            configuracao.chave_deepseek,
            configuracao.modelo_deepseek,
            configuracao.tempo_limite_deepseek_ms,
        )
    )


def _resposta(
    perfil: Perfil,
    resultado: ResultadoInsights,
    aviso: str | None,
) -> dict[str, Any]:
    """Converte o resultado do provedor no payload da API.

    Um único ponto de conversão: os dois provedores devolvem o mesmo tipo, então
    não existe caminho em que a resposta da IA e a do fallback tenham campos
    diferentes.
    """
    return {
        "perfil": perfil.identificador,
        "origem": resultado.origem,
        "resumo": resultado.resumo,
        "destaques_positivos": resultado.destaques_positivos,
        "pontos_de_atencao": resultado.pontos_de_atencao,
        "recomendacoes": resultado.recomendacoes,
        "numeros_citados": resultado.numeros_citados,
        "aviso": aviso,
    }
