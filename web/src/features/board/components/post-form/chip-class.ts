import { cn } from "@/shared/lib/utils";

/** A choice button of the post form. */
export function chipClass(active: boolean) {
  return cn(
    "border px-2.5 py-1 font-mono text-xs transition-colors rounded-[var(--radius-button)]",
    active
      ? "border-[var(--ring)] bg-[var(--surface-2)]"
      : "border-[var(--border)] bg-[var(--surface)] text-[var(--text-muted)] hover:text-[var(--text)]",
  );
}
