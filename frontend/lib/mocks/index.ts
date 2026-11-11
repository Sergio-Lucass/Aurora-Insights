/**
 * Dados de exemplo do simulador (T7).
 *
 * `base-da-demo.json` **não é inventado**: é uma captura das respostas reais do
 * backend, gerada com o mesmo código que serve a API:
 *
 * - `paineis.<perfil>` = saída de `paineis.montar_painel` para o último mês
 *   completo (outubro/2026);
 * - `insights.<perfil>` = saída do `ProvedorDeterministico`, que é o mesmo
 *   texto que a API devolve quando a IA está fora. O campo `aviso` fica nulo
 *   porque aqui não houve falha — a origem `fallback` já diz que o texto é
 *   gerado por template.
 *
 * Para regenerar quando a base ou as fórmulas mudarem, rode a partir de
 * `backend/` (mesmo caminho usado na captura): carregue a base, monte o painel
 * dos três perfis e serialize o payload com `ensure_ascii=False`. O hash da base
 * fica registrado no arquivo, então é possível saber a que versão dos CSVs os
 * números correspondem.
 *
 * A partir da T8, quando a interface passar a chamar a API, este arquivo deixa
 * de ser lido — o `services/chat.ts` decide a fonte em um único lugar.
 */

import dados from "./base-da-demo.json";
import type { DashboardResposta, InsightsResposta, PerfilResposta } from "@/types/api";

interface BaseDaDemo {
  hash_base: string;
  data_referencia: string;
  data_limite: string;
  mes: string;
  validacao: { erros: number; avisos: number; observacoes: number };
  perfis: PerfilResposta[];
  paineis: Record<string, DashboardResposta>;
  insights: Record<string, InsightsResposta>;
}

/**
 * O JSON é convertido uma única vez. O TypeScript não consegue provar que o
 * arquivo tem o formato do contrato (ele infere `string` para `unidade`, por
 * exemplo), então a afirmação é explícita e local — mas o conteúdo foi produzido
 * pelos modelos Pydantic do backend, não escrito à mão.
 */
export const baseDaDemo = dados as unknown as BaseDaDemo;
