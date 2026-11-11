/**
 * Relógio da demo.
 *
 * A data de referência vem do backend (`/api/health`, campo `data_referencia`),
 * porque ela é configuração do servidor: mudar o cenário para outra data não
 * deve exigir editar o frontend. O horário é fixo em 09:00 — a manhã de
 * segunda-feira do briefing — e não o relógio da máquina, para que a demo seja
 * idêntica em qualquer execução.
 *
 * Cada mensagem é criada um minuto depois da anterior, o que dá a sensação de
 * conversa sem introduzir aleatoriedade.
 */

const HORA_DA_DEMO = 9;

export function inicioDaDemo(dataReferencia: string): Date {
  const [ano, mes, dia] = dataReferencia.split("-").map(Number);
  if (!ano || !mes || !dia) {
    // O backend sempre manda ISO; isto só protege contra payload corrompido.
    // O relógio local é o último recurso para o balão ter horário — e o rodapé
    // continua mostrando a data da base, então a procedência não se perde.
    return new Date();
  }
  return new Date(ano, mes - 1, dia, HORA_DA_DEMO, 0, 0, 0);
}

export function horarioDaMensagem(inicio: Date, indice: number): Date {
  return new Date(inicio.getTime() + indice * 60_000);
}

export function formatarHorario(momento: Date): string {
  return new Intl.DateTimeFormat("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(momento);
}
