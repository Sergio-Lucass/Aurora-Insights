import { PainelDoPerfil } from "@/components/dashboard/painel-do-perfil";

/**
 * Página inicial: o painel web dos gestores.
 *
 * O painel é um Client Component porque troca de perfil e carrega dados sob
 * demanda; a página continua sendo Server Component e não carrega segredo. A
 * conversa do briefing foi preservada em `/conversa`.
 */
export default function Home() {
  return (
    <main className="min-h-dvh">
      <PainelDoPerfil />
    </main>
  );
}
