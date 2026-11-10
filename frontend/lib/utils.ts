import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Junta classes condicionais resolvendo conflito do Tailwind.
 *
 * `clsx` monta a lista e `twMerge` garante que a última classe vence
 * (`px-2 px-4` vira `px-4`). É a função que todo componente do shadcn/ui usa,
 * por isso mora em `lib/` e não dentro de um componente.
 */
export function cn(...classes: ClassValue[]): string {
  return twMerge(clsx(classes));
}
