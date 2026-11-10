"""Validação da base da Aurora.

Três níveis, com consequências diferentes:

- `erro`: a base não pode ser usada (referência quebrada, valor impossível,
  contagem fora do contrato ou dado posterior à data da demo). Interrompe o
  startup.
- `aviso`: situação inesperada que não impede a demo, mas precisa ser vista.
- `observacao`: característica conhecida da base, que os payloads vão declarar em
  `meta_info` (dias sem venda, lojas sem base no ano anterior etc.).

Execução direta, para inspeção do relatório:
    python -m app.data.validation
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

import pandas as pd

from app.data.loader import DadosAurora, carregar_dados_aurora
from app.erros import ErroDeAplicacao

Severidade = Literal["erro", "aviso", "observacao"]

# Contrato da base do desafio. Se algum arquivo for trocado por outro conjunto,
# o startup falha em vez de servir números de uma base diferente.
LINHAS_ESPERADAS: dict[str, int] = {
    "lojas": 120,
    "vendedores": 1095,
    "usuarios": 1101,
    "vendas_diarias_vendedor": 80136,
    "metas_loja": 480,
    "metas_vendedor": 3750,
    "vendas_loja_ano_anterior": 10262,
}

# Diferença tolerada entre o rateio das metas por vendedor e a meta da loja
# (arredondamento de centavos na geração da base).
TOLERANCIA_META = 0.05

PADRAO_MES = re.compile(r"^\d{4}-\d{2}$")


class ErroDeValidacao(ErroDeAplicacao, RuntimeError):
    """A base carregada não passou nas verificações obrigatórias.

    Entra na hierarquia de ``ErroDeAplicacao`` (503, dados indisponíveis) para
    que o handler global saiba respondê-la caso seja levantada em tempo de
    requisição, e mantém ``RuntimeError`` como base para não quebrar nenhum
    ``except`` anterior.
    """


@dataclass(frozen=True)
class Ocorrencia:
    severidade: Severidade
    codigo: str
    detalhe: str


@dataclass(frozen=True)
class RelatorioValidacao:
    contagens: dict[str, int]
    ocorrencias: tuple[Ocorrencia, ...]

    @property
    def erros(self) -> tuple[Ocorrencia, ...]:
        return tuple(ocorrencia for ocorrencia in self.ocorrencias if ocorrencia.severidade == "erro")

    @property
    def avisos(self) -> tuple[Ocorrencia, ...]:
        return tuple(ocorrencia for ocorrencia in self.ocorrencias if ocorrencia.severidade == "aviso")

    @property
    def observacoes(self) -> tuple[Ocorrencia, ...]:
        return tuple(ocorrencia for ocorrencia in self.ocorrencias if ocorrencia.severidade == "observacao")

    def resumo(self) -> dict[str, int]:
        return {
            "erros": len(self.erros),
            "avisos": len(self.avisos),
            "observacoes": len(self.observacoes),
        }


def validar_dados_aurora(
    dados: DadosAurora, *, data_referencia: date, data_limite: date
) -> RelatorioValidacao:
    """Verifica integridade, consistência e características conhecidas da base."""
    ocorrencias: list[Ocorrencia] = []
    contagens = {nome: len(quadro) for nome, quadro in dados.tabelas().items()}

    ocorrencias.extend(_verificar_contagens(contagens))
    ocorrencias.extend(_verificar_referencias(dados))
    ocorrencias.extend(_verificar_formato_mes(dados))
    ocorrencias.extend(_verificar_intervalos(dados))
    ocorrencias.extend(_verificar_consistencia_vendas(dados))
    ocorrencias.extend(_verificar_rateio_metas(dados))
    ocorrencias.extend(_verificar_vigencia_contrato(dados))
    ocorrencias.extend(_verificar_cronologia(dados, data_referencia=data_referencia, data_limite=data_limite))
    ocorrencias.extend(_descrever_caracteristicas(dados))

    return RelatorioValidacao(contagens=contagens, ocorrencias=tuple(ocorrencias))


def garantir_validade(relatorio: RelatorioValidacao) -> None:
    """Interrompe a execução quando a base tem erro."""
    if not relatorio.erros:
        return

    details = "\n".join(f"- [{ocorrencia.codigo}] {ocorrencia.detalhe}" for ocorrencia in relatorio.erros)
    raise ErroDeValidacao(f"a base da Aurora falhou na validação:\n{details}")


def _verificar_contagens(contagens: dict[str, int]) -> list[Ocorrencia]:
    ocorrencias: list[Ocorrencia] = []
    for tabela, esperado in LINHAS_ESPERADAS.items():
        atual = contagens.get(tabela)
        if atual != esperado:
            ocorrencias.append(
                Ocorrencia(
                    "erro",
                    "CONTAGEM_INESPERADA",
                    f"{tabela}: {atual} linhas, esperado {esperado}",
                )
            )
    return ocorrencias


def _verificar_referencias(dados: DadosAurora) -> list[Ocorrencia]:
    verificacoes = (
        ("vendedores", "loja_id", dados.lojas, "loja_id"),
        ("vendas_diarias_vendedor", "loja_id", dados.lojas, "loja_id"),
        ("vendas_diarias_vendedor", "vendedor_id", dados.vendedores, "vendedor_id"),
        ("metas_loja", "loja_id", dados.lojas, "loja_id"),
        ("metas_vendedor", "vendedor_id", dados.vendedores, "vendedor_id"),
        ("metas_vendedor", "loja_id", dados.lojas, "loja_id"),
        ("usuarios", "vendedor_id", dados.vendedores, "vendedor_id"),
        ("vendas_loja_ano_anterior", "loja_id", dados.lojas, "loja_id"),
    )

    ocorrencias: list[Ocorrencia] = []
    for tabela, coluna, pai, chave_pai in verificacoes:
        filho = dados.tabelas()[tabela]
        conhecidos = pai[chave_pai]
        orfaos = int((~filho[coluna].dropna().isin(conhecidos)).sum())
        if orfaos:
            ocorrencias.append(
                Ocorrencia(
                    "erro",
                    "REFERENCIA_INVALIDA",
                    f"{tabela}.{coluna}: {orfaos} valor(es) sem correspondência em {chave_pai}",
                )
            )

    # A meta do vendedor tem de apontar para a loja em que ele trabalha.
    metas = dados.metas_vendedor[["vendedor_id", "loja_id"]].merge(
        dados.vendedores[["vendedor_id", "loja_id"]],
        on="vendedor_id",
        how="left",
        suffixes=("_meta", "_cadastro"),
    )
    trocadas = int((metas["loja_id_meta"] != metas["loja_id_cadastro"]).sum())
    if trocadas:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "META_EM_LOJA_DIFERENTE",
                f"{trocadas} meta(s) de vendedor registradas em loja diferente do cadastro",
            )
        )
    return ocorrencias


def _verificar_formato_mes(dados: DadosAurora) -> list[Ocorrencia]:
    ocorrencias: list[Ocorrencia] = []
    for tabela in (dados.metas_loja, dados.metas_vendedor):
        invalidas = int((~tabela["mes"].astype(str).str.match(PADRAO_MES)).sum())
        if invalidas:
            ocorrencias.append(
                Ocorrencia("erro", "MES_INVALIDO", f"{invalidas} valor(es) de 'mes' fora de AAAA-MM")
            )
    return ocorrencias


def _verificar_intervalos(dados: DadosAurora) -> list[Ocorrencia]:
    def negativo(quadro: pd.DataFrame, coluna: str, label: str) -> Ocorrencia | None:
        quantidade = int((quadro[coluna] < 0).sum())
        if not quantidade:
            return None
        return Ocorrencia("erro", "VALOR_NEGATIVO", f"{label}.{coluna}: {quantidade} valor(es) negativo(s)")

    alvos = (
        (dados.vendas_diarias_vendedor, "valor_vendido", "vendas_diarias_vendedor"),
        (dados.vendas_diarias_vendedor, "vendas", "vendas_diarias_vendedor"),
        (dados.vendas_diarias_vendedor, "pecas", "vendas_diarias_vendedor"),
        (dados.vendas_diarias_vendedor, "atendimentos", "vendas_diarias_vendedor"),
        (dados.vendas_loja_ano_anterior, "valor_vendido", "vendas_loja_ano_anterior"),
        (dados.vendas_loja_ano_anterior, "vendas", "vendas_loja_ano_anterior"),
        (dados.vendas_loja_ano_anterior, "pecas", "vendas_loja_ano_anterior"),
    )

    ocorrencias = [ocorrencia for quadro, coluna, label in alvos if (ocorrencia := negativo(quadro, coluna, label))]

    metas_invalidas = int((dados.metas_loja["meta_valor"] <= 0).sum())
    if metas_invalidas:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "META_INVALIDA",
                f"metas_loja.meta_valor: {metas_invalidas} meta(s) não positiva(s)",
            )
        )

    escalas_invalidas = int((dados.metas_vendedor["dias_escalados"] <= 0).sum())
    if escalas_invalidas:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "ESCALA_INVALIDA",
                f"metas_vendedor.dias_escalados: {escalas_invalidas} valor(es) não positivo(s)",
            )
        )

    metas_de_vendedor_invalidas = int((dados.metas_vendedor["meta_valor"] <= 0).sum())
    if metas_de_vendedor_invalidas:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "META_INVALIDA",
                f"metas_vendedor.meta_valor: {metas_de_vendedor_invalidas} meta(s) não positiva(s)",
            )
        )
    return ocorrencias


def _verificar_consistencia_vendas(dados: DadosAurora) -> list[Ocorrencia]:
    ocorrencias: list[Ocorrencia] = []
    vendas = dados.vendas_diarias_vendedor

    vendas_acima_atendimentos = int((vendas["vendas"] > vendas["atendimentos"]).sum())
    if vendas_acima_atendimentos:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "VENDAS_MAIOR_QUE_ATENDIMENTOS",
                f"{vendas_acima_atendimentos} dia(s) com vendas acima dos atendimentos",
            )
        )

    pecas_abaixo_vendas = int((vendas["pecas"] < vendas["vendas"]).sum())
    if pecas_abaixo_vendas:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "PECAS_MENOR_QUE_VENDAS",
                f"{pecas_abaixo_vendas} dia(s) com peças abaixo das vendas",
            )
        )

    valor_sem_venda = int(
        ((vendas["vendas"] == 0) & (vendas["valor_vendido"] > 0)).sum()
    )
    if valor_sem_venda:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "VALOR_SEM_VENDA",
                f"{valor_sem_venda} dia(s) com valor vendido e nenhuma venda",
            )
        )
    return ocorrencias


def _verificar_rateio_metas(dados: DadosAurora) -> list[Ocorrencia]:
    ocorrencias: list[Ocorrencia] = []

    rateios = (
        dados.metas_vendedor.groupby(["loja_id", "mes"], as_index=False)["meta_valor"]
        .sum()
        .rename(columns={"meta_valor": "rateio"})
    )
    comparacao = rateios.merge(dados.metas_loja, on=["loja_id", "mes"], how="outer")
    sem_par = int(comparacao["rateio"].isna().sum() + comparacao["meta_valor"].isna().sum())
    if sem_par:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "META_SEM_RATEIO",
                f"{sem_par} loja-mês sem correspondência entre meta da loja e metas de vendedor",
            )
        )

    comparados = comparacao.dropna(subset=["rateio", "meta_valor"])
    divergentes = comparados[(comparados["rateio"] - comparados["meta_valor"]).abs() > TOLERANCIA_META]
    if len(divergentes):
        amostra = ", ".join(
            f"{registro.loja_id}/{registro.mes} (diferença {registro.rateio - registro.meta_valor:+.2f})"
            for registro in divergentes.head(3).itertuples()
        )
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "RATEIO_DIVERGENTE",
                f"{len(divergentes)} loja-mês com rateio fora da tolerância de "
                f"R$ {TOLERANCIA_META:.2f} — {amostra}",
            )
        )
    return ocorrencias


def _verificar_vigencia_contrato(dados: DadosAurora) -> list[Ocorrencia]:
    combinado = dados.vendas_diarias_vendedor.merge(
        dados.vendedores[["vendedor_id", "data_admissao", "data_desligamento"]],
        on="vendedor_id",
        how="left",
    )

    antes_admissao = int((combinado["data"] < combinado["data_admissao"]).sum())
    apos_desligamento = int(
        (combinado["data_desligamento"].notna() & (combinado["data"] > combinado["data_desligamento"])).sum()
    )

    ocorrencias: list[Ocorrencia] = []
    if antes_admissao:
        ocorrencias.append(
            Ocorrencia("erro", "VENDA_ANTES_DA_ADMISSAO", f"{antes_admissao} venda(s) antes da admissão")
        )
    if apos_desligamento:
        ocorrencias.append(
            Ocorrencia("erro", "VENDA_APOS_DESLIGAMENTO", f"{apos_desligamento} venda(s) após o desligamento")
        )
    return ocorrencias


def _verificar_cronologia(
    dados: DadosAurora, *, data_referencia: date, data_limite: date
) -> list[Ocorrencia]:
    ocorrencias: list[Ocorrencia] = []
    ultima_venda = dados.vendas_diarias_vendedor["data"].max().date()
    ultima_data_ano_anterior = dados.vendas_loja_ano_anterior["data"].max().date()

    if ultima_venda > data_limite:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "DADO_POSTERIOR_A_DEMO",
                f"última venda em {ultima_venda}, depois do corte {data_limite}",
            )
        )
    if ultima_data_ano_anterior > data_limite:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "DADO_POSTERIOR_A_DEMO",
                f"base do ano anterior termina em {ultima_data_ano_anterior}, depois do corte {data_limite}",
            )
        )
    if data_limite >= data_referencia:
        ocorrencias.append(
            Ocorrencia(
                "erro",
                "CORTE_INVALIDO",
                f"o corte dos dados ({data_limite}) deveria ser anterior à data da demo ({data_referencia})",
            )
        )
    return ocorrencias


def _descrever_caracteristicas(dados: DadosAurora) -> list[Ocorrencia]:
    vendas = dados.vendas_diarias_vendedor
    ocorrencias: list[Ocorrencia] = []

    primeiro_dia = vendas["data"].min().date()
    ultimo_dia = vendas["data"].max().date()
    quantidade_dias = int(vendas["data"].nunique())
    # Só o mês inteiramente anterior ao último dia com dados está fechado.
    ultimo_mes_completo = (ultimo_dia.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    ocorrencias.append(
        Ocorrencia(
            "observacao",
            "PERIODO_BASE",
            f"vendas de {primeiro_dia} a {ultimo_dia} ({quantidade_dias} dias); "
            f"último mês completo: {ultimo_mes_completo}",
        )
    )

    dias_por_loja = vendas.groupby("loja_id")["data"].nunique()
    distribuicao = ", ".join(
        f"{quantidade} loja(s) com {days} dias"
        for days, quantidade in dias_por_loja.value_counts().sort_index(ascending=False).items()
    )
    cobertura_menor = sorted(
        dias_por_loja[dias_por_loja < dias_por_loja.max()].index.tolist()
    )
    ocorrencias.append(
        Ocorrencia(
            "observacao",
            "COBERTURA_LOJA_DIA",
            f"{distribuicao}; lojas com cobertura menor: {', '.join(cobertura_menor)}",
        )
    )

    sem_venda = int((vendas["valor_vendido"] == 0).sum())
    ocorrencias.append(
        Ocorrencia(
            "observacao",
            "DIAS_SEM_VENDA",
            f"{sem_venda} dia(s) de escala sem venda — contam como dia trabalhado e "
            f"entram na conversão",
        )
    )

    sem_atendimento = int((vendas["atendimentos"] == 0).sum())
    ocorrencias.append(
        Ocorrencia(
            "observacao",
            "DIAS_SEM_ATENDIMENTO",
            f"{sem_atendimento} dia(s) sem atendimento — conversão indefinida nesses dias",
        )
    )

    gerentes = dados.vendedores.loc[dados.vendedores["cargo"] == "gerente", "vendedor_id"]
    gerentes_sem_meta = int((~gerentes.isin(dados.metas_vendedor["vendedor_id"])).sum())
    ocorrencias.append(
        Ocorrencia(
            "observacao",
            "GERENTES_SEM_META",
            f"{gerentes_sem_meta} gerente(s) vendem mas não têm meta individual; "
            f"o atingimento da loja inclui as vendas deles",
        )
    )

    lojas = set(dados.lojas["loja_id"])
    lojas_com_ano_anterior = set(dados.vendas_loja_ano_anterior["loja_id"])
    sem_ano_anterior = sorted(lojas - lojas_com_ano_anterior)
    ocorrencias.append(
        Ocorrencia(
            "observacao",
            "LOJAS_SEM_BASE_ANTERIOR",
            f"{len(sem_ano_anterior)} loja(s) sem base no ano anterior: "
            f"{', '.join(sem_ano_anterior)}",
        )
    )

    ano_anterior_sem_atendimentos = not {"atendimentos"} <= set(
        dados.vendas_loja_ano_anterior.columns
    )
    if ano_anterior_sem_atendimentos:
        ocorrencias.append(
            Ocorrencia(
                "observacao",
                "ANO_ANTERIOR_SEM_ATENDIMENTOS",
                "a base do ano anterior não tem atendimentos: comparação ano a ano "
                "cobre valor, volume e preço médio, não conversão",
            )
        )

    return ocorrencias


def _principal() -> int:
    from app.config import configuracao

    dados = carregar_dados_aurora(configuracao.diretorio_dados)
    relatorio = validar_dados_aurora(
        dados, data_referencia=configuracao.data_referencia, data_limite=configuracao.data_limite
    )

    print(f"base: {configuracao.diretorio_dados}")
    print(f"hash: {dados.hash_conteudo}")
    for nome, quantidade in relatorio.contagens.items():
        print(f"  {nome}: {quantidade} linhas")
    resumo = relatorio.resumo()
    print(
        f"erros: {resumo['erros']} | avisos: {resumo['avisos']} | "
        f"observacoes: {resumo['observacoes']}"
    )
    for ocorrencia in relatorio.ocorrencias:
        print(f"  [{ocorrencia.severidade}] {ocorrencia.codigo}: {ocorrencia.detalhe}")

    return 1 if relatorio.erros else 0


if __name__ == "__main__":
    raise SystemExit(_principal())
