import type { NextConfig } from "next";

/**
 * Configuração do Next.js.
 *
 * Não há proxy nem reescrita de rota: o navegador chama a API diretamente em
 * `NEXT_PUBLIC_API_URL` (padrão `http://localhost:8000`). O backend já libera
 * essa origem no CORS, e manter a chamada direta deixa visível no DevTools qual
 * requisição falhou — o que ajuda na demo.
 *
 * `reactStrictMode` fica ligado para os efeitos rodarem duas vezes em
 * desenvolvimento. É o que expõe efeito sem limpeza cedo, em vez de esconder.
 */
const nextConfig: NextConfig = {
  reactStrictMode: true,
};

export default nextConfig;
