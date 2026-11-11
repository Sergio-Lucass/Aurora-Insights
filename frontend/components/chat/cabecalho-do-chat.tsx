import { Sparkles } from "lucide-react";

import type { PerfilResposta } from "@/types/api";

/**
 * Cabeçalho da conversa.
 *
 * Identifica o assistente (Aurora Insights) e o perfil selecionado, que é uma
 * exigência do prompt: quem está lendo precisa saber de qual recorte são os
 * números. O perfil vem do backend; a tela não escolhe escopo.
 */
export function CabecalhoDoChat({ perfil }: { perfil: PerfilResposta | null }) {
  return (
    <header className="flex items-center gap-3 border-b bg-card px-4 py-3">
      <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
        <Sparkles className="size-5" />
      </span>

      <div className="min-w-0 flex-1">
        <h1 className="truncate text-sm font-semibold">Aurora Insights</h1>
        <p className="truncate text-xs text-muted-foreground">
          {perfil
            ? `${perfil.nome} · ${perfil.papel} · ${perfil.escopo}`
            : "Assistente da Rede Aurora"}
        </p>
      </div>

      {/* O ponto verde comunica "a conversa está pronta", não uma conexão
          externa: não existe integração real com o WhatsApp nesta entrega. */}
      <span
        className="size-2 rounded-full bg-emerald-500"
        title="Conversa ativa"
        aria-label="Conversa ativa"
      />
    </header>
  );
}
