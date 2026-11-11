/**
 * Normalização de texto para busca e comparação.
 *
 * Remove acento, diferenciação de caixa e espaço nas pontas. É a mesma regra
 * usada pela busca de perfis e pela busca do ranking: quem digita "patricia"
 * não deve precisar acertar o acento de "Patrícia", e "l043" deve achar "L043".
 */
export function normalizarTexto(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}
