"use client";

import { useState } from "react";
import { Send } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

/**
 * Campo de pergunta da conversa.
 *
 * Enter envia; Shift+Enter quebra a linha — o comportamento que qualquer pessoa
 * espera de um chat. O envio é bloqueado enquanto há requisição em andamento,
 * para não existirem duas respostas fora de ordem.
 */
export function CampoDeMensagem({
  aoEnviar,
  desabilitado,
}: {
  aoEnviar: (texto: string) => void;
  desabilitado: boolean;
}) {
  const [texto, setTexto] = useState("");

  const podeEnviar = texto.trim().length > 0 && !desabilitado;

  function enviar() {
    if (!podeEnviar) return;
    const limpo = texto.trim();
    // Limpa antes de enviar: se a requisição falhar, o balão de erro aparece e a
    // pergunta já está registrada na conversa (e o "tentar novamente" a repete).
    setTexto("");
    aoEnviar(limpo);
  }

  return (
    <form
      className="flex items-end gap-2"
      onSubmit={(evento) => {
        evento.preventDefault();
        enviar();
      }}
    >
      <Textarea
        value={texto}
        onChange={(evento) => setTexto(evento.target.value)}
        onKeyDown={(evento) => {
          if (evento.key === "Enter" && !evento.shiftKey) {
            evento.preventDefault();
            enviar();
          }
        }}
        rows={1}
        placeholder="Pergunte alguma coisa sobre o seu recorte…"
        aria-label="Mensagem para a Aurora"
        className="max-h-32 min-h-10 resize-none"
      />
      <Button
        type="submit"
        size="icon"
        disabled={!podeEnviar}
        aria-label="Enviar mensagem"
      >
        <Send className="size-4" />
      </Button>
    </form>
  );
}
