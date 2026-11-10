/**
 * Plugins de CSS.
 *
 * Tailwind 3.4 usa o plugin `tailwindcss` no PostCSS. O Tailwind 4 trocaria
 * isso por `@tailwindcss/postcss` e dispensaria o `tailwind.config.ts` — a
 * configuração em TypeScript foi escolhida por ser a que o shadcn/ui gera e
 * documenta, e por manter as cores do tema em um único arquivo legível.
 */
const config = {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
};

export default config;
