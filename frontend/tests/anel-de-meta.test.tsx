import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AnelDeMeta } from "@/components/metrics/anel-de-meta";

/**
 * Testes do anel de meta.
 *
 * O componente é puro, então o HTML estático prova o arco (`stroke-dasharray` /
 * `stroke-dashoffset`), o texto central e o rótulo acessível. A conta do arco
 * não é reproduzida no teste: verifica-se a relação (offset maior que zero
 * quando falta meta, zero quando bate) e o número exibido.
 */
describe("anel de meta", () => {
  it("coloca o percentual no centro e desenha um arco incompleto abaixo de 100%", () => {
    const html = renderToStaticMarkup(<AnelDeMeta atingimento={0.964} />);

    expect(html).toContain("<svg");
    expect(html).toContain('role="img"');
    expect(html).toContain("Atingimento da meta: 96,4%");
    expect(html).toContain("stroke-dasharray");
    expect(html).toContain("da meta");

    const deslocamento = html.match(/stroke-dashoffset="([\d.]+)"/)?.[1];
    expect(deslocamento).toBeDefined();
    expect(Number(deslocamento)).toBeGreaterThan(0);
  });

  it("satura o arco em 100% e mantém o número real no centro", () => {
    const html = renderToStaticMarkup(<AnelDeMeta atingimento={1.03} />);

    expect(html).toContain("103,0%");
    expect(html).toContain('stroke-dashoffset="0"');
    expect(html).toContain("Atingimento da meta: 103,0%");
  });

  it("declara ausência de meta em vez de desenhar zero", () => {
    const html = renderToStaticMarkup(<AnelDeMeta atingimento={null} />);

    expect(html).toContain("sem meta");
    expect(html).not.toContain("<svg");
  });
});
