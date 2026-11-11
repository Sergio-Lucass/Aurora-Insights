import { SimuladorDeConversa } from "@/components/chat/simulador-de-conversa";

/**
 * Página inicial (T7): o simulador de WhatsApp do Aurora Insights.
 *
 * O componente da conversa é cliente (tem estado de mensagens), mas a página
 * continua sendo um Server Component: nada de segredo passa por aqui, e a
 * moldura de celular sai no primeiro HTML, sem esperar JavaScript.
 */
export default function Home() {
  return (
    <main className="h-dvh">
      <SimuladorDeConversa />
    </main>
  );
}
