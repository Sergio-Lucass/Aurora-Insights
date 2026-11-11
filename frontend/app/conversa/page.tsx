import type { Metadata } from "next";

import { SimuladorDeConversa } from "@/components/chat/simulador-de-conversa";

export const metadata: Metadata = {
  title: "Conversa — Aurora Insights",
  description:
    "O resumo de segunda-feira no formato de conversa, preservado para a demonstração do canal.",
};

/**
 * Rota da conversa.
 *
 * Mantém o simulador de WhatsApp que já existia: o painel web é a superfície
 * principal dos gestores, e esta rota preserva a metáfora de entrega do resumo
 * curto. As duas telas usam o mesmo contrato da API.
 */
export default function Conversa() {
  return (
    <main className="h-dvh">
      <SimuladorDeConversa />
    </main>
  );
}
