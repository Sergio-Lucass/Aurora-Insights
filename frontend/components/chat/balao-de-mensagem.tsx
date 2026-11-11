import { cn } from "@/lib/utils";
import { formatarHorario } from "@/lib/tempo";
import { BalaoDeResposta } from "./balao-de-resposta";
import { BalaoDeResumo } from "./balao-de-resumo";
import type { Mensagem } from "@/types/chat";

/**
 * Balão de mensagem.
 *
 * A pessoa fala à direita, em azul; a Aurora responde à esquerda, em cartão —
 * a convenção visual que o WhatsApp ensina. O horário aparece em toda mensagem,
 * como o prompt pede, e vem do relógio fixo da demo (`lib/tempo.ts`), não do
 * relógio da máquina.
 *
 * O balão de resumo ocupa a largura quase inteira porque carrega o anel de meta
 * e os micro-cartões; a resposta a uma pergunta usa a mesma largura por causa
 * das listas de recomendações. Só a bolha de texto da pessoa é estreita.
 */
export function BalaoDeMensagem({ mensagem }: { mensagem: Mensagem }) {
  const daPessoa = mensagem.autor === "pessoa";
  const ehCartao = mensagem.conteudo.tipo !== "texto";

  return (
    <div className={cn("flex w-full", daPessoa ? "justify-end" : "justify-start")}>
      <div
        className={cn(
          "rounded-2xl px-3 py-2 text-sm shadow-sm",
          daPessoa
            ? "max-w-[85%] rounded-br-sm bg-primary text-primary-foreground"
            : "rounded-bl-sm border bg-card text-card-foreground",
          !daPessoa && ehCartao ? "w-full max-w-[94%]" : "max-w-[85%]",
        )}
      >
        {mensagem.conteudo.tipo === "texto" ? (
          <p className="whitespace-pre-wrap leading-snug">
            {mensagem.conteudo.texto}
          </p>
        ) : mensagem.conteudo.tipo === "resposta" ? (
          <BalaoDeResposta insights={mensagem.conteudo.insights} />
        ) : (
          <BalaoDeResumo
            painel={mensagem.conteudo.painel}
            insights={mensagem.conteudo.insights}
          />
        )}

        <span
          className={cn(
            "mt-1 block text-right text-[10px] tabular-nums",
            daPessoa ? "text-primary-foreground/70" : "text-muted-foreground",
          )}
        >
          {formatarHorario(mensagem.horario)}
        </span>
      </div>
    </div>
  );
}
