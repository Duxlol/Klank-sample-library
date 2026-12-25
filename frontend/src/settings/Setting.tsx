import type { ReactNode } from "react";

export const BUTTON =
  "h-9 shrink-0 rounded-lg bg-raised px-3 whitespace-nowrap hover:bg-selected disabled:opacity-50";

export function SettingGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section aria-label={title} className="mt-6">
      <h3 className="font-semibold text-dim">{title}</h3>
      {children}
    </section>
  );
}

interface SettingProps {
  title: string;
  detail?: string | null;
  children: ReactNode;
}

/** One line of the settings: what it is on the left, and what changes it on the right. */
export function Setting({ title, detail, children }: SettingProps) {
  return (
    <div className="flex min-h-15 items-center gap-4 border-b border-line py-2">
      <div className="min-w-0 flex-1">
        <p>{title}</p>
        {detail && <p className="text-sm break-words text-dim">{detail}</p>}
      </div>
      <div className="flex flex-col items-end gap-1">{children}</div>
    </div>
  );
}
