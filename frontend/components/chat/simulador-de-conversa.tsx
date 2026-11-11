"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { horarioDaMensagem, inicioDaDemo } from "@/lib/tempo";
import { mensagemDeErro } from "@/services/api";
import {
  gerarResumoDoPerfil,
  listarPerfisDisponiveis,
  obterEstadoDaBase,
} from "@/services/chat";
import type { PerfilResposta } from "@/types/api";
import type { Autor, Conteudo, EstadoDaBase, Mensagem } from "@/types/chat";

import { BotaoDeSegunda } from "./botao-de-segunda";
import { CabecalhoDoChat } from "./cabecalho-do-chat";
import { CampoDeMensagem } from "./campo-de-mensagem";
import { ListaDeMensagens } from "./lista-de-mensagens";
import { RodapeDoChat } from "./rodape-do-chat";
import { SeletorDePerfil } from "./seletor-de-perfil";

/**
 * Simulador de conversa do Aurora Insights (T7).
 *
 * Por que este componente concentra o estado: a conversa é uma só tela com um
 * único fluxo (perfil → pedido → resposta). Distribuir o estado entre os balões
 * criaria sincronização entre irmãos sem ganho — cada componente abaixo recebe
 * dado pronto e devolve evento.
 *
 * Regras que valem aqui:
 *
 * - **cada perfil tem a própria conversa**; trocar de perfil não mistura
 *   histórico nem refaz o pedido se a conversa já foi carregada;
 * - **uma requisição por perfil** ao mesmo tempo, o que impede resposta
 *   duplicada quando o React roda o efeito duas vezes (StrictMode);
 * - **nenhum número é calculado na tela**: o balão mostra o painel que o backend
 *   mandou;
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
  const [ultimaAcao, setUltimaAcao] = useState<Acao | null>(null);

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
      setUltimaAcao(acao);
      setEnviandoEm(perfil);

      if (acao.tipo === "pergunta" && opcoes.registrarPergunta) {
        registrarMensagem(perfil, "pessoa", { tipo: "texto", texto: acao.pergunta });
      }

      try {
        const resultado = await gerarResumoDoPerfil(
          perfil,
          acao.tipo === "pergunta" ? acao.pergunta : null,
        );
        registrarMensagem(perfil, "aurora", { tipo: "resumo", ...resultado });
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
    if (!perfilAtivo || !ultimaAcao) return;
    setErroDoEnvio(null);
    void executar(perfilAtivo, ultimaAcao, { registrarPergunta: false });
  }, [perfilAtivo, ultimaAcao, executar]);

  const perfilSelecionado =
    perfis.find((perfil) => perfil.identificador === perfilAtivo) ?? null;
  const conversa = perfilAtivo ? (conversas[perfilAtivo] ?? []) : [];
  // `perfilAtivo !== null` é obrigatório: sem ele, dois `null` fariam a
  // comparação passar e o balão de digitação apareceria antes de existir perfil
  // — exatamente o estado inicial da página.
  const enviandoAqui = perfilAtivo !== null && enviandoEm === perfilAtivo;
  const erroAqui =
    erroDoEnvio && erroDoEnvio.perfil === perfilAtivo ? erroDoEnvio.mensagem : null;
  const pronto = estadoDosPerfis === "pronto";

  return (
    <div className="flex h-full justify-center bg-muted/40">
      {/* Moldura de celular centralizada no desktop: a metáfora do WhatsApp Web,
          que é o que a demo precisa comunicar em cinco minutos. */}
      <div className="flex h-full w-full max-w-md flex-col overflow-hidden border-x bg-background shadow-xl">
        <CabecalhoDoChat perfil={perfilSelecionado} />

        {perfis.length > 0 && (
          <SeletorDePerfil
            perfis={perfis}
            ativo={perfilAtivo}
            aoSelecionar={setPerfilAtivo}
          />
        )}

        {estadoDosPerfis === "erro" ? (
          <div className="flex flex-1 items-center justify-center p-6">
            <div className="max-w-[88%]">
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
              <BotaoDeSegunda
                aoClicar={() => {
                  if (perfilAtivo) void executar(perfilAtivo, { tipo: "resumo" });
                }}
                desabilitado={!pronto || !perfilAtivo || enviandoAqui}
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

        <RodapeDoChat base={base} />
      </div>
    </div>
  );
}
