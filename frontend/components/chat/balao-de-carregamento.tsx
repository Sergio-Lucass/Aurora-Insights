/**
 * Indicador de digitação.
 *
 * Não é decoração: a chamada de insights pode levar segundos (a IA tem 15 s de
 * tempo limite no backend antes do fallback). Sem este balão, a tela ficaria
 * parada e a impressão seria de travamento.
 */
export function BalaoDeCarregamento() {
  return (
    <div className="flex justify-start">
      <div className="flex items-center gap-1 rounded-2xl rounded-bl-sm border bg-card px-3 py-2.5 shadow-sm">
        <span className="sr-only">Aurora está digitando</span>
        {[0, 150, 300].map((atraso) => (
          <span
            key={atraso}
            className="size-1.5 animate-bounce rounded-full bg-muted-foreground/60"
            style={{ animationDelay: `${atraso}ms` }}
          />
        ))}
      </div>
    </div>
  );
}
