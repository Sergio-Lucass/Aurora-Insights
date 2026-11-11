import { AlertTriangle, RefreshCw } from "lucide-react";

import { Button } from "@/components/ui/button";

/**
 * Balão de erro com tentativa novamente.
 *
 * O prompt exige estado de erro explícito. O texto vem de `mensagemDeErro`, que
 * já inclui o id da requisição quando a API respondeu — é o que liga o que o
 * usuário viu ao log do servidor.
 *
 * O botão repete a última ação (o resumo do perfil ou a pergunta), não uma ação
 * genérica: assim "tentar novamente" recupera exatamente o que falhou.
 */
export function BalaoDeErro({
  mensagem,
  aoTentarNovamente,
}: {
  mensagem: string;
  aoTentarNovamente: () => void;
}) {
  return (
    <div className="flex justify-start">
      <div className="max-w-[85%] space-y-2 rounded-2xl rounded-bl-sm border border-destructive/40 bg-destructive/5 px-3 py-2 text-sm shadow-sm">
        <p className="flex items-start gap-2 text-destructive">
          <AlertTriangle className="mt-0.5 size-4 shrink-0" />
          <span>{mensagem}</span>
        </p>
        <Button variant="outline" size="sm" onClick={aoTentarNovamente}>
          <RefreshCw className="size-4" />
          Tentar novamente
        </Button>
      </div>
    </div>
  );
}
