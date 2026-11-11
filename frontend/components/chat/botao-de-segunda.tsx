import { CalendarClock } from "lucide-react";

import { Button } from "@/components/ui/button";

/**
 * Botão "Simular envio de segunda-feira" (exigência do prompt).
 *
 * Dispara o mesmo pedido de resumo que aconteceria no envio automático das 9h.
 * Fica na T7 porque a demonstração precisa do botão visível na tela; na T8 ele
 * passa a buscar o resumo da API em vez dos dados de exemplo — sem mudar a
 * interface.
 */
export function BotaoDeSegunda({
  aoClicar,
  desabilitado,
}: {
  aoClicar: () => void;
  desabilitado: boolean;
}) {
  return (
    <Button
      type="button"
      variant="outline"
      className="w-full"
      onClick={aoClicar}
      disabled={desabilitado}
    >
      <CalendarClock className="size-4" />
      Simular envio de segunda-feira
    </Button>
  );
}
