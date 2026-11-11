import { CalendarClock } from "lucide-react";

import { Button } from "@/components/ui/button";

/**
 * Botão "Simular envio de segunda-feira" (exigência do prompt).
 *
 * Dispara o mesmo pedido de resumo que aconteceria no envio automático das 9h.
 * É a ação primária do rodapé da conversa: na demo, é o clique que reproduz o
 * cenário do briefing sem esperar o relógio. O pedido vai para a mesma fonte de
 * dados dos chips e do campo de pergunta.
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
      variant="default"
      className="w-full"
      onClick={aoClicar}
      disabled={desabilitado}
    >
      <CalendarClock className="size-4" aria-hidden="true" />
      Simular envio de segunda-feira
    </Button>
  );
}
