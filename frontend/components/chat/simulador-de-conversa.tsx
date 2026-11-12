"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { BarraLateral } from "@/components/layout/barra-lateral";
import { baixarResumo } from "@/lib/exportar";
import { primeiroNome } from "@/lib/perfis";
import { horarioDaMensagem, inicioDaDemo } from "@/lib/tempo";
import { mensagemDeErro } from "@/services/api";
import {
  gerarResumoDoPerfil,
  listarPerfisDisponiveis,
  obterEstadoDaBase,
} from "@/services/chat";
import type { PerfilResposta } from "@/types/api";
import type { Autor, Conteudo, EstadoDaBase, Mensagem } from "@/types/chat";

import { CabecalhoDoChat } from "./cabecalho-do-chat";
import { CampoDeMensagem } from "./campo-de-mensagem";
import { ChipsDePergunta } from "./chips-de-pergunta";
import { ListaDeMensagens } from "./lista-de-mensagens";

/**
 * Simulador de conversa do Aurora Insights.
 *
 * Por que este componente concentra o estado: a conversa é uma só tela com um
 * único fluxo (perfil → pedido → resposta). Distribuir o estado entre os balões
 * criaria sincronização entre irmãos sem ganho — cada componente abaixo recebe
 * dado pronto e devolve evento.
 *
 * Layout: moldura de celular centralizada, pequena em qualquer tela, como o
 * briefing exige ("WhatsApp não é painel: tela pequena"). A lista de perfis é
 * uma gaveta aberta pelo botão do cabeçalho, não uma coluna fixa.
 *
 * A primeira mensagem é o resumo do período com o painel gráfico — anel de meta,
 * indicadores, comparações e destaques. As respostas às perguntas, feitas pelos
 * chips de sugestão ou pelo campo, são texto, como o card "Resumo da Aurora" do
 * painel: repetir o gráfico a cada pergunta faria o mesmo desenho aparecer
 * várias vezes.
 *
 * Regras que valem aqui:
 *
 * - **cada perfil tem a própria conversa**; trocar de perfil não mistura
 *   histórico nem refaz o pedido se a conversa já foi carregada;
 * - **uma requisição por perfil** ao mesmo tempo, o que impede resposta
 *   duplicada quando o React roda o efeito duas vezes (StrictMode);
 * - **nenhum número é calculado na tela**: o balão mostra o painel que o backend
 *   mandou, e a exportação copia os mesmos formatadores;
 * - **carregando, erro e vazio são estados explícitos**, como o prompt exige.
 */

type Acao = { tipo: "resumo" } | { tipo: "pergunta"; pergunta: string };

type EstadoDosPerfis = "carregando" | "pronto" | "erro";

export function SimuladorDeConversa() {
  const [perfis, setPerfis] = useState<PerfilResposta[]>([]);
  const [base, setBase] = useState<EstadoDaBase | null>(null);
  const [estadoDosPerfis, setEstadoDosPerfis] = useState<EstadoDosPerfis>("carregando");
  const [erroDosPerfis, setErroDosPerfis] = useState<string | null>(null);

  const [perfilAtivo, setPerfilAtivo] = useState<string | null>(null);
  const [conversas, setConversas] = useState<Record<string, Mensagem[]>>({});
  const [enviandoEm, setEnviandoEm] = useState<string | null>(null);
  const [erroDoEnvio, setErroDoEnvio] = useState<{ perfil: string; mensagem: string } | null>(
    null,
  );
  /** Última ação de cada perfil: o "tentar novamente" repete a ação daquele perfil. */
  const [ultimaAcaoPorPerfil, setUltimaAcaoPorPerfil] = useState<
    Record<string, Acao>
  >({});

  /** Gaveta da lista de perfis — a única navegação, já que a página é pequena. */
  const [menuAberto, setMenuAberto] = useState(false);

  /** Contador de mensagens: define o id e o minuto de cada balão. */
  const sequencia = useRef(0);
  /** Perfis com requisição em andamento (guarda contra pedido duplicado). */
  const emAndamento = useRef(new Set<string>());

  /**
   * Início da conversa: data de referência do backend às 09:00.
   *
   * O relógio é fixo de propósito — a demo precisa mostrar a mesma hora em
   * qualquer execução, e a data é configuração do servidor, não do navegador.
   */
  const inicio = useMemo(
    () => (base ? inicioDaDemo(base.dataReferencia) : null),
    [base],
  );

  const registrarMensagem = useCallback(
    (perfil: string, autor: Autor, conteudo: Conteudo) => {
      const indice = sequencia.current;
      sequencia.current += 1;
      const horario = inicio
        ? horarioDaMensagem(inicio, indice)
        : // Só alcançável se a base não carregou; nesse estado a conversa nem é
          // exibida. O relógio local nunca é usado como fonte normal.
          new Date();

      setConversas((anterior) => ({
        ...anterior,
        [perfil]: [
          ...(anterior[perfil] ?? []),
          { id: `m${indice}`, autor, horario, conteudo },
        ],
      }));
    },
    [inicio],
  );

  /**
   * Executa uma ação (resumo do período ou pergunta) contra a fonte de dados.
   *
   * `registrarPergunta` existe para o "tentar novamente": a pergunta já está na
   * conversa, então repetir o pedido não pode duplicar o balão da pessoa.
   */
  const executar = useCallback(
    async (
      perfil: string,
      acao: Acao,
      opcoes: { registrarPergunta: boolean } = { registrarPergunta: true },
    ) => {
      if (emAndamento.current.has(perfil)) return;

      emAndamento.current.add(perfil);
      setErroDoEnvio(null);
      setUltimaAcaoPorPerfil((atual) => ({ ...atual, [perfil]: acao }));
      setEnviandoEm(perfil);

      if (acao.tipo === "pergunta" && opcoes.registrarPergunta) {
        registrarMensagem(perfil, "pessoa", { tipo: "texto", texto: acao.pergunta });
      }

      try {
        const resultado = await gerarResumoDoPerfil(
          perfil,
          acao.tipo === "pergunta" ? acao.pergunta : null,
        );
        registrarMensagem(
          perfil,
          "aurora",
          acao.tipo === "pergunta"
            ? { tipo: "resposta", insights: resultado.insights }
            : { tipo: "resumo", ...resultado },
        );
      } catch (erro) {
        // A mensagem já traz o id da requisição quando a API respondeu.
        setErroDoEnvio({ perfil, mensagem: mensagemDeErro(erro) });
      } finally {
        emAndamento.current.delete(perfil);
        // Só limpa se ainda for este perfil: outra conversa pode estar em curso.
        setEnviandoEm((atual) => (atual === perfil ? null : atual));
      }
    },
    [registrarMensagem],
  );

  /** Carrega perfis e procedência da base, em paralelo. */
  const carregarTudo = useCallback(async () => {
    setEstadoDosPerfis("carregando");
    setErroDosPerfis(null);
    try {
      const [lista, estadoDaBase] = await Promise.all([
        listarPerfisDisponiveis(),
        obterEstadoDaBase(),
      ]);
      setPerfis(lista.perfis);
      setBase(estadoDaBase);
      setEstadoDosPerfis("pronto");
      // Abre a conversa do primeiro perfil (Marcos, a rede inteira), que é o
      // recorte mais amplo e o que o briefing usa como ponto de partida.
      setPerfilAtivo(lista.perfis[0]?.identificador ?? null);
    } catch (erro) {
      setErroDosPerfis(mensagemDeErro(erro));
      setEstadoDosPerfis("erro");
    }
  }, []);

  useEffect(() => {
    void carregarTudo();
  }, [carregarTudo]);

  // Hidrata a conversa do perfil assim que ele é aberto pela primeira vez.
  useEffect(() => {
    if (!perfilAtivo || !inicio) return;
    if ((conversas[perfilAtivo]?.length ?? 0) > 0) return;
    void executar(perfilAtivo, { tipo: "resumo" });
  }, [perfilAtivo, inicio, conversas, executar]);

  const tentarNovamente = useCallback(() => {
    if (!perfilAtivo) return;
    const acao = ultimaAcaoPorPerfil[perfilAtivo];
    if (!acao) return;
    setErroDoEnvio(null);
    void executar(perfilAtivo, acao, { registrarPergunta: false });
  }, [perfilAtivo, ultimaAcaoPorPerfil, executar]);

  const perfilSelecionado =
    perfis.find((perfil) => perfil.identificador === perfilAtivo) ?? null;
  const conversa = perfilAtivo ? (conversas[perfilAtivo] ?? []) : [];

  /**
   * Último resumo da conversa aberta.
   *
   * É dele que saem o mês do cabeçalho, a disponibilidade da exportação e o
   * chip de comissão. A varredura roda ao contrário porque o resumo mais novo é
   * o que interessa; a conversa tem poucos itens.
   */
  const ultimoResumo = useMemo(() => {
    for (let indice = conversa.length - 1; indice >= 0; indice -= 1) {
      const conteudo = conversa[indice].conteudo;
      if (conteudo.tipo === "resumo") return conteudo;
    }
    return null;
  }, [conversa]);

  const exportacaoDisponivel = ultimoResumo !== null;
  const mostrarComissao =
    ultimoResumo !== null && ultimoResumo.painel.comissao_propria !== null;

  const exportar = useCallback(() => {
    if (!ultimoResumo) return;
    baixarResumo(ultimoResumo.painel, ultimoResumo.insights);
  }, [ultimoResumo]);

  const selecionarPerfil = useCallback((identificador: string) => {
    setPerfilAtivo(identificador);
    setMenuAberto(false);
  }, []);

  // `perfilAtivo !== null` é obrigatório: sem ele, dois `null` fariam a
  // comparação passar e o balão de digitação apareceria antes de existir perfil
  // — exatamente o estado inicial da página.
  const enviandoAqui = perfilAtivo !== null && enviandoEm === perfilAtivo;
  const erroAqui =
    erroDoEnvio && erroDoEnvio.perfil === perfilAtivo ? erroDoEnvio.mensagem : null;
  const pronto = estadoDosPerfis === "pronto";

  const propsDaBarra = {
    perfis,
    ativo: perfilAtivo,
    aoSelecionar: selecionarPerfil,
    base,
    hrefDoModo: "/",
    rotuloDoModo: "Modo painel",
  };

  return (
    // Moldura de celular, pequena em qualquer tela. O briefing é explícito —
    // "WhatsApp não é painel: tela pequena" —, então o layout largo de duas
    // colunas foi descartado: a lista de perfis é uma gaveta sobre a conversa,
    // aberta pelo botão do cabeçalho.
    <div className="flex h-dvh justify-center bg-slate-100 sm:p-4">
      <div className="relative flex h-full w-full max-w-[430px] flex-col overflow-hidden bg-white shadow-xl sm:rounded-3xl sm:ring-1 sm:ring-slate-200">
        {menuAberto && (
          <div className="absolute inset-0 z-40 flex">
            <div
              className="absolute inset-0 bg-slate-900/40"
              onClick={() => setMenuAberto(false)}
              aria-hidden="true"
            />
            <aside className="relative z-50 flex h-full w-[86%] max-w-[330px] bg-white shadow-xl">
              <BarraLateral {...propsDaBarra} aoFechar={() => setMenuAberto(false)} />
            </aside>
          </div>
        )}

        <section className="flex min-h-0 flex-1 flex-col">
          <CabecalhoDoChat
            perfil={perfilSelecionado}
            periodo={ultimoResumo?.painel.periodo ?? null}
            base={base}
            aoAbrirMenu={() => setMenuAberto(true)}
            aoExportar={exportar}
            exportacaoDisponivel={exportacaoDisponivel}
          />

          {estadoDosPerfis === "erro" ? (
            <div className="flex flex-1 items-center justify-center bg-slate-50 p-6">
              <div className="w-full max-w-xl">
                <ListaDeMensagens
                  mensagens={[]}
                  enviando={false}
                  erro={erroDosPerfis ?? "Não foi possível carregar a conversa."}
                  aoTentarNovamente={() => void carregarTudo()}
                />
              </div>
            </div>
          ) : (
            <>
              <ListaDeMensagens
                mensagens={conversa}
                enviando={enviandoAqui}
                erro={erroAqui}
                aoTentarNovamente={tentarNovamente}
              />

              <div className="space-y-2 border-t bg-card p-3">
                <ChipsDePergunta
                  aoPerguntar={(pergunta) => {
                    if (perfilAtivo) {
                      void executar(perfilAtivo, { tipo: "pergunta", pergunta });
                    }
                  }}
                  desabilitado={
                    !pronto || !perfilAtivo || enviandoAqui || !ultimoResumo
                  }
                  mostrarComissao={mostrarComissao}
                  linkDoPainel={
                    perfilSelecionado
                      ? {
                          href: `/?perfil=${encodeURIComponent(perfilSelecionado.identificador)}`,
                          rotulo: `Ver painel de ${primeiroNome(perfilSelecionado.nome)}`,
                        }
                      : undefined
                  }
                />

                <CampoDeMensagem
                  aoEnviar={(texto) => {
                    if (perfilAtivo) {
                      void executar(perfilAtivo, { tipo: "pergunta", pergunta: texto });
                    }
                  }}
                  desabilitado={!pronto || !perfilAtivo || enviandoAqui}
                />
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
