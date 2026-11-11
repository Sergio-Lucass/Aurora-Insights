import { cn } from "@/lib/utils";
import type { PerfilResposta } from "@/types/api";

/**
 * Seletor dos perfis da demo (Marcos, Patrícia, Diego e Bianca).
 *
 * A lista vem de `/api/profiles`, que resolve o escopo no servidor. Este
 * componente não monta escopo nem filtra dado: só escolhe qual conversa abrir.
 * Como cada perfil tem a sua própria conversa, trocar de perfil não mistura
 * histórico — é o comportamento descrito no planejamento.
 */
export function SeletorDePerfil({
  perfis,
  ativo,
  aoSelecionar,
}: {
  perfis: PerfilResposta[];
  ativo: string | null;
  aoSelecionar: (identificador: string) => void;
}) {
  return (
    <div
      className="flex gap-2 overflow-x-auto border-b bg-muted/40 px-3 py-2"
      role="tablist"
      aria-label="Perfis da demonstração"
    >
      {perfis.map((perfil) => {
        const selecionado = perfil.identificador === ativo;
        return (
          <button
            key={perfil.identificador}
            type="button"
            role="tab"
            aria-selected={selecionado}
            onClick={() => aoSelecionar(perfil.identificador)}
            className={cn(
              "shrink-0 rounded-full border px-3 py-1.5 text-left text-xs transition-colors",
              selecionado
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-background hover:bg-accent",
            )}
          >
            <span className="block font-medium">{primeiroNome(perfil.nome)}</span>
            <span
              className={cn(
                "block",
                selecionado ? "text-primary-foreground/80" : "text-muted-foreground",
              )}
            >
              {rotuloDoEscopo(perfil)}
            </span>
          </button>
        );
      })}
    </div>
  );
}

function primeiroNome(nome: string): string {
  return nome.split(" ")[0] ?? nome;
}

/**
 * Rótulo curto do escopo, para caber no seletor do celular.
 *
 * `escopo` cru só é legível para rede, regional e loja. Na visão do vendedor o
 * CSV guarda o código da pessoa (`C0031`), que não diz nada a quem está lendo a
 * tela: ali o rótulo diz o que importa — os números são só os dela.
 */
function rotuloDoEscopo(perfil: PerfilResposta): string {
  return perfil.escopo_tipo === "vendedor" ? "só a minha" : perfil.escopo;
}
