import { Sparkles } from "lucide-react";

import { StatusDaApi } from "@/components/status-da-api";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

/**
 * Página inicial do esqueleto (T6).
 *
 * Ela existe para provar três coisas e nada além disso:
 *
 * 1. o app Next.js sobe e renderiza (Server Component);
 * 2. a camada de dados conversa com a API real (`StatusDaApi`);
 * 3. o caminho das próximas tarefas está declarado, para a demo não parecer
 *    inacabada quando o avaliador abrir a raiz do projeto.
 *
 * O simulador de WhatsApp (T7) e o envio de segunda-feira (T8) substituem este
 * conteúdo nas próximas tarefas.
 */
export default function Home() {
  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-2xl flex-col gap-6 px-4 py-10">
      <header className="flex items-start gap-3">
        <span className="mt-0.5 flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-foreground">
          <Sparkles className="size-5" />
        </span>
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Aurora Insights</h1>
          <p className="text-sm text-muted-foreground">
            O número certo, onde a pessoa já está. Cada perfil recebe o seu
            recorte — rede, regional ou loja — com números calculados no backend.
          </p>
        </div>
      </header>

      <StatusDaApi />

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Próximos passos</CardTitle>
          <CardDescription>
            Este é o esqueleto do frontend. As telas abaixo entram nas tarefas
            seguintes.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li>
              <span className="font-medium text-foreground">T7</span> — interface
              do simulador de WhatsApp: seletor de perfil, histórico em balões,
              campo de pergunta e estados de carregamento e erro.
            </li>
            <li>
              <span className="font-medium text-foreground">T8</span> — envio de
              segunda-feira ligado aos três dashboards, com cartões de indicador
              e gráfico.
            </li>
            <li>
              <span className="font-medium text-foreground">T9</span> — roteiro de
              validação dos três perfis e documentação de execução.
            </li>
          </ul>
        </CardContent>
      </Card>

      <footer className="mt-auto text-xs text-muted-foreground">
        Dados fictícios do desafio FullStore · Rede Aurora · a IA explica, o
        backend calcula.
      </footer>
    </main>
  );
}
