import { formatarData } from "@/lib/formatacao";
import type { EstadoDaBase } from "@/types/chat";

/**
 * Rodapé com a procedência dos números.
 *
 * Uma linha, sempre visível no modo Dev: de onde vieram os dados (exemplo
 * capturado da API ou API ao vivo), o hash da base, as datas e o resumo da
 * validação. É a resposta curta para a pergunta do briefing — "como alguém
 * confia num número que chegou pelo WhatsApp?" — e evita que a demo mostre
 * número sem dizer a que base ele pertence.
 *
 * No modo Apresentação este rodapé é ocultado pelo alternador da barra lateral.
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
    base.modo === "exemplo"
      ? "dados de exemplo capturados da API"
      : "dados da API";

  const validacao = base.validacao
    ? `${base.validacao.erros} erro(s) · ${base.validacao.avisos} aviso(s) · ${base.validacao.observacoes} observação(ões)`
    : "validação indisponível";

  const completo = [
    origem,
    `base ${base.hashBase ?? "—"}`,
    `referência ${formatarData(base.dataReferencia)}`,
    `dados até ${formatarData(base.dataLimite)}`,
    validacao,
  ].join(" · ");

  return (
    <footer className="border-t bg-card px-3 py-1.5 text-[10px] text-muted-foreground">
      <p className="flex flex-wrap items-center gap-x-1.5 gap-y-0.5" title={completo}>
        <span>{origem}</span>
        <span aria-hidden="true">•</span>
        <span>base {base.hashBase ?? "—"}</span>
        <span aria-hidden="true">•</span>
        <span>referência {formatarData(base.dataReferencia)}</span>
        <span aria-hidden="true">•</span>
        <span>dados até {formatarData(base.dataLimite)}</span>
        <span aria-hidden="true">•</span>
        <span>{validacao}</span>
      </p>
    </footer>
  );
}
