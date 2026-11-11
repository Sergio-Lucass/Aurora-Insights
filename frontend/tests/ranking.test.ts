import { describe, expect, it } from "vitest";

import { baseDaDemo } from "@/lib/mocks";
import { filtrarRanking, recortarRanking } from "@/lib/ranking";

const ranking = baseDaDemo.paineis.marcos.ranking;

describe("ranking", () => {
  it("filtra por referência e por nome sem acento e sem caixa", () => {
    expect(
      filtrarRanking(ranking, "l043").map((item) => item.referencia),
    ).toEqual(["L043"]);

    const primeiro = ranking[0];
    const termo = primeiro.nome.slice(0, 6).toLowerCase();
    expect(
      filtrarRanking(ranking, termo).some(
        (item) => item.referencia === primeiro.referencia,
      ),
    ).toBe(true);
  });

  it("respeita o limite sem busca e mostra todos quando pedido", () => {
    expect(recortarRanking(ranking, "", 10, false)).toHaveLength(10);
    expect(recortarRanking(ranking, "", 10, true)).toHaveLength(
      ranking.length,
    );
  });

  it("com busca ativa, devolve todos os resultados, sem cortar no limite", () => {
    const filtrado = filtrarRanking(ranking, "L0");
    expect(filtrado.length).toBeGreaterThan(10);
    expect(recortarRanking(ranking, "L0", 10, false)).toHaveLength(
      filtrado.length,
    );
  });
});
