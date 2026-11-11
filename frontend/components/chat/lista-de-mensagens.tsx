"use client";

import { useEffect, useRef } from "react";

import { BalaoDeCarregamento } from "./balao-de-carregamento";
import { BalaoDeErro } from "./balao-de-erro";
import { BalaoDeMensagem } from "./balao-de-mensagem";
import type { Mensagem } from "@/types/chat";

/**
 * Histórico da conversa.
 *
 * Rola sozinho para o fim quando chega mensagem nova, quando a Aurora começa a
 * "digitar" e quando aparece erro — sem isso, a resposta chegaria fora da área
 * visível. `role="log"` com `aria-live` faz o leitor de tela anunciar a resposta,
 * que é a mesma informação que a rolagem dá a quem enxerga.
 */
export function ListaDeMensagens({
  mensagens,
  enviando,
  erro,
  aoTentarNovamente,
}: {
  mensagens: Mensagem[];
  enviando: boolean;
  erro: string | null;
  aoTentarNovamente: () => void;
}) {
  const fim = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // `block: "end"` mantém o fim da conversa visível. A rolagem é suave quando
    // o sistema permite animação; com `prefers-reduced-motion`, salta direto.
    const suave =
      typeof window !== "undefined" &&
      !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    fim.current?.scrollIntoView({
      block: "end",
      behavior: suave ? "smooth" : "auto",
    });
  }, [mensagens.length, enviando, erro]);

  return (
    <div
      className="flex-1 overflow-y-auto bg-muted/20 px-3 py-4"
      role="log"
      aria-live="polite"
      aria-label="Conversa com a Aurora"
    >
      <div className="flex flex-col gap-2">
        {mensagens.map((mensagem) => (
          <BalaoDeMensagem key={mensagem.id} mensagem={mensagem} />
        ))}
        {enviando && <BalaoDeCarregamento />}
        {erro && <BalaoDeErro mensagem={erro} aoTentarNovamente={aoTentarNovamente} />}
        <div ref={fim} />
      </div>
    </div>
  );
}
