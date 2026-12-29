import { Glide } from "../Glide";
import type { FilterCounts } from "../api/client";
import type { Filters } from "./filters";
import { countKind, type Kind, KINDS, type PickedKind, UNTAGGED } from "./kinds";
import { formatNumber, shortNumber, t } from "../language";

interface Props {
  counts: FilterCounts | null;
  /** The numbers already follow this filter, except for the total. */
  type: Filters["type"];
  /** Null picks every kind. Undefined marks nothing as picked. */
  picked: PickedKind | null | undefined;
  onPick: (picked: PickedKind | null) => void;
  /** How many sounds came online that the user has not looked at yet. */
  newSounds: number;
  onShowNew: () => void;
}

const BUTTON =
  "flex w-full items-center rounded-xl px-3 text-left -outline-offset-2 hover:bg-raised";

/** The kinds of sound in the sidebar. The picked one opens to show its smaller groups. */
export function KindList({ counts, type, picked, onPick, newSounds, onShowNew }: Props) {
  // Every sound is a one-shot, a loop or unknown, also when it has no kind yet.
  const total = counts?.sample_type
    .filter(({ value }) => !type || value === type)
    .reduce((sum, { count }) => sum + count, 0);

  return (
    <nav aria-label={t("Kinds of sound")} className="min-h-0 flex-1 overflow-y-auto">
      {/* A button cannot hold another one, so the first lies behind the texts of the row. */}
      <div
        className={`${BUTTON} relative h-11 gap-1 font-semibold ${picked === null ? "bg-raised" : ""}`}
      >
        <button
          aria-pressed={picked === null}
          aria-labelledby="every-kind every-kind-count"
          onClick={() => {
            onPick(null);
          }}
          className="absolute inset-0 rounded-xl -outline-offset-2"
        />
        <span id="every-kind" className="pointer-events-none flex-1 leading-5">
          {t("Every kind")}
        </span>
        {newSounds > 0 && (
          <button
            title={t("Show what is new in Klank’s free library")}
            onClick={onShowNew}
            className="relative shrink-0 rounded-full bg-ink px-1.5 text-xs leading-5 font-bold whitespace-nowrap text-window"
          >
            {t("{count} new", { count: shortNumber(newSounds) })}
          </button>
        )}
        <span id="every-kind-count" className="pointer-events-none flex">
          <Count value={total} />
        </span>
      </div>
      {[...KINDS, UNTAGGED].map((kind) => {
        const open = picked?.kind === kind;
        return (
          <div key={kind.name}>
            <button
              aria-pressed={open}
              onClick={() => {
                onPick(open && picked.part === null ? null : { kind, part: null });
              }}
              className={`${BUTTON} h-11 gap-2 font-semibold ${open ? "bg-raised" : ""}`}
              style={{ color: open ? kind.color : undefined }}
            >
              <Shape kind={kind} />
              <span className="flex-1 whitespace-nowrap">{t(kind.name)}</span>{" "}
              <Count value={counts && countKind(counts, { kind, part: null })} />
            </button>
            <Glide as="fold">
              {open && kind.parts.length > 0 && (
                <div className="py-1 pl-10">
                  {kind.parts.map((part) => (
                    <button
                      key={part}
                      aria-pressed={picked.part === part}
                      onClick={() => {
                        onPick({ kind, part: picked.part === part ? null : part });
                      }}
                      className={`${BUTTON} h-7 text-sm ${picked.part === part ? "bg-raised" : ""}`}
                      style={{ color: picked.part === part ? kind.color : undefined }}
                    >
                      <span className="flex-1">{t(part)}</span>{" "}
                      <Count value={counts && countKind(counts, { kind, part })} />
                    </button>
                  ))}
                </div>
              )}
            </Glide>
          </div>
        );
      })}
    </nav>
  );
}

function Count({ value }: { value: number | null | undefined }) {
  return (
    <span className="text-sm font-medium text-dim tabular-nums">
      {value != null && formatNumber(value)}
    </span>
  );
}

export function Shape({ kind }: { kind: Kind }) {
  return (
    <svg
      viewBox="0 0 63 100"
      preserveAspectRatio="none"
      className="h-6 w-8 shrink-0"
      fill={kind.color}
      aria-hidden
    >
      {kind.shape.map((height, index) => (
        <rect key={index} x={index * 4} y={50 - height / 2} width={2.6} height={height} />
      ))}
    </svg>
  );
}
