import type { Metadata } from "next";
import type { ReactNode } from "react";

import "./globals.css";

export const metadata: Metadata = {
  title: "Aurora Insights",
  description:
    "Dashboards personalizados com IA para a Rede Aurora — cada perfil recebe o número certo, onde já está.",
};

/**
 * Layout raiz.
 *
 * Só define `lang`, fontes e o container de altura total. A moldura de
 * "celular centralizado no desktop" (a metáfora do WhatsApp Web) é da T7: aqui
 * ainda é o esqueleto, e amarrar a moldura agora obrigaria a desmontá-la na
 * próxima tarefa.
 */
export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR">
      <body className="min-h-dvh bg-muted/40">{children}</body>
    </html>
  );
}
