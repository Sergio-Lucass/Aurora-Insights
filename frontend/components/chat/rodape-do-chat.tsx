import type { EstadoDaBase } from "@/types/chat";

/**
 * Rodapé com a procedência dos números.
 *
 * Uma linha, sempre visível: de onde vieram os dados (exemplo capturado da API
 * ou API ao vivo), o hash da base e o resumo da validação. É a resposta curta
 * para a pergunta do briefing — "como alguém confia num número que chegou pelo
 * WhatsApp?" — e evita que a demo mostre número sem dizer a que base ele
 * pertence.
 *
 * Substitui o cartão de status da T6: os mesmos dados, no lugar onde não
 * competem com a conversa.
 */
export function RodapeDoChat({ base }: { base: EstadoDaBase | null }) {
  if (!base) {
    return (
      <footer className="border-t bg-card px-3 py-1.5 text-[10px] text-muted-foreground">
        carregando a base…
      </footer>
    );
  }

  const origem =
    base.modo === "exemplo" ? "dados de exemplo capturados da API" : "dados da API";

  return (
    <footer className="border-t bg-card px-3 py-1.5 text-[10px] text-muted-foreground">
      {/* `block truncate`: sem `block`, o `truncate` não corta num elemento
          inline e a linha estouraria a largura da moldura no celular. */}
      <span className="block truncate">
        {origem} · hash {base.hashBase ?? "—"}
        {base.validacao
          ? ` · ${base.validacao.erros} erro(s), ${base.validacao.avisos} aviso(s), ${base.validacao.observacoes} observação(ões)`
          : ""}
      </span>
    </footer>
  );
}
