"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, RefreshCw } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { consultarSaude, mensagemDeErro, URL_DA_API } from "@/services/api";
import type { SaudeResposta } from "@/types/api";

/**
 * Cartão que consome `GET /api/health`.
 *
 * É o critério de aceite da T6: prova que o app sobe, que a camada de dados
 * (`services/api.ts`) funciona e que o contrato de `types/api.ts` bate com o
 * backend.
 *
 * Os três estados são explícitos, como o briefing exige — carregando, sucesso e
 * erro — e nenhum deles é implícito: não existe tela vazia sem explicação nem
 * falha silenciosa.
 */
type Estado =
  | { situacao: "carregando" }
  | { situacao: "ok"; saude: SaudeResposta }
  | { situacao: "erro"; mensagem: string };

export function StatusDaApi() {
  const [estado, setEstado] = useState<Estado>({ situacao: "carregando" });

  const carregar = useCallback(async (aindaVale: () => boolean) => {
    setEstado({ situacao: "carregando" });
    try {
      const saude = await consultarSaude();
      // Em React StrictMode o efeito roda duas vezes: sem esta checagem, a
      // primeira resposta sobrescreveria o estado de uma requisição mais nova.
      if (aindaVale()) setEstado({ situacao: "ok", saude });
    } catch (erro) {
      if (aindaVale()) {
        setEstado({ situacao: "erro", mensagem: mensagemDeErro(erro) });
      }
    }
  }, []);

  useEffect(() => {
    let ativo = true;
    void carregar(() => ativo);
    return () => {
      ativo = false;
    };
  }, [carregar]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          {estado.situacao === "carregando" && (
            <Loader2 className="size-4 animate-spin text-muted-foreground" />
          )}
          {estado.situacao === "ok" && (
            <CheckCircle2 className="size-4 text-emerald-600" />
          )}
          {estado.situacao === "erro" && (
            <AlertTriangle className="size-4 text-destructive" />
          )}
          API do Aurora Insights
        </CardTitle>
        <CardDescription className="font-mono text-xs">{URL_DA_API}</CardDescription>
      </CardHeader>

      <CardContent className="space-y-4 text-sm">
        {estado.situacao === "carregando" && (
          <p className="text-muted-foreground">Consultando o estado da API…</p>
        )}

        {estado.situacao === "ok" && <DetalhesDaSaude saude={estado.saude} />}

        {estado.situacao === "erro" && (
          <div className="space-y-3">
            <p className="text-destructive">{estado.mensagem}</p>
            <p className="text-muted-foreground">
              Confira se o backend está rodando em{" "}
              <code className="rounded bg-muted px-1 py-0.5 text-xs">
                uvicorn app.main:app --port 8000
              </code>
              .
            </p>
            <Button
              variant="outline"
              size="sm"
              onClick={() => void carregar(() => true)}
            >
              <RefreshCw className="size-4" />
              Tentar novamente
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function DetalhesDaSaude({ saude }: { saude: SaudeResposta }) {
  const totalDeLinhas = Object.values(saude.contagens).reduce(
    (soma, quantidade) => soma + quantidade,
    0,
  );

  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2">
      <dt className="text-muted-foreground">Situação</dt>
      <dd className="font-medium">
        {saude.situacao === "ok" ? "operacional" : "degradada"}
      </dd>

      <dt className="text-muted-foreground">Data da demo</dt>
      <dd className="font-medium">{saude.data_referencia}</dd>

      <dt className="text-muted-foreground">Dados até</dt>
      <dd className="font-medium">{saude.data_limite}</dd>

      <dt className="text-muted-foreground">Base carregada</dt>
      <dd className="font-medium">
        {saude.dados_carregados ? "sim" : "não"} ·{" "}
        {totalDeLinhas.toLocaleString("pt-BR")} linhas em{" "}
        {Object.keys(saude.contagens).length} tabelas
      </dd>

      <dt className="text-muted-foreground">Hash da base</dt>
      <dd className="font-mono text-xs">{saude.hash_base ?? "—"}</dd>

      <dt className="text-muted-foreground">Validação</dt>
      <dd className="font-medium">
        {saude.validacao
          ? `${saude.validacao.erros} erro(s), ${saude.validacao.avisos} aviso(s), ${saude.validacao.observacoes} observação(ões)`
          : "sem relatório"}
      </dd>
    </dl>
  );
}
