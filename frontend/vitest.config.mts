import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

/**
 * Configuração dos testes do frontend.
 *
 * Decisões:
 *
 * - **ambiente `node`**: os testes cobrem funções puras e o HTML gerado por
 *   `renderToStaticMarkup`. Nenhum deles precisa de DOM, então não há jsdom —
 *   uma dependência a menos e testes mais rápidos.
 * - **alias `@`**: o mesmo do `tsconfig.json`; sem isso o Vitest não resolve
 *   `@/lib/...` e o teste acabaria importando por caminho relativo diferente do
 *   usado na aplicação.
 * - **JSX automático**: o `tsconfig` deixa `jsx: preserve` para o Next, então
 *   sem esta opção o Vite 8 (Oxc) entrega o JSX sem transformar e o teste não
 *   compila. `oxc`, e não `esbuild`: a partir do Vite 8 o transform é do Oxc.
 */
export default defineConfig({
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./", import.meta.url)),
    },
  },
  oxc: {
    jsx: { runtime: "automatic" },
  },
  test: {
    environment: "node",
    include: ["tests/**/*.test.ts", "tests/**/*.test.tsx"],
  },
});
