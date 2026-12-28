"use client";

import { Plus, X } from "lucide-react";

import { Input } from "@/shared/ui/input";
import { cn } from "@/shared/lib/utils";
import { useI18n } from "@/shared/providers/i18n-provider";
import { chipClass } from "./chip-class";
import type { PollDraft } from "./use-poll-draft";

const CERCO_TEAM_CHOICES = [1, 2, 3] as const;
const MAX_OPTIONS = 10;

/** Poll mode, options and capacity. */
export function PollFields({
  draft,
  isEditing,
  isCercoTeam,
  minParticipants,
}: {
  draft: PollDraft;
  isEditing: boolean;
  isCercoTeam: boolean;
  /** Students already in: the capacity can't go below. */
  minParticipants: number;
}) {
  const { t } = useI18n();
  const {
    cercoMax,
    setCercoMax,
    capMode,
    setCapMode,
    customMax,
    setCustomMax,
    pollMode,
    setPollMode,
    options,
    setOptions,
    pollMulti,
    setPollMulti,
    participate,
    setParticipate,
    pollPublic,
    setPollPublic,
  } = draft;
  const isOptions = pollMode === "options";
  const isAttendance = pollMode === "attendance";

  function updateOption(i: number, value: string) {
    setOptions((prev) => prev.map((o, idx) => (idx === i ? value : o)));
  }

  return (
    <>
          {/* Poll-mode selector — only when creating a poll. */}
          {!isEditing && (
            <div>
              <label className="mb-1 block font-mono text-xs text-[var(--text-muted)]">
                {t("postForm.pollModeLabel")}
              </label>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setPollMode("attendance")}
                  aria-pressed={pollMode === "attendance"}
                  className={chipClass(pollMode === "attendance")}
                >
                  {t("postForm.pollAttendance")}
                </button>
                <button
                  type="button"
                  onClick={() => setPollMode("options")}
                  aria-pressed={pollMode === "options"}
                  className={chipClass(pollMode === "options")}
                >
                  {t("postForm.pollOptions")}
                </button>
              </div>
            </div>
          )}

          {/* Options editor (create only). */}
          {isOptions && !isEditing && (
            <div className="border border-dashed border-[var(--border)] p-3 rounded-[var(--radius-inner)]">
              <label className="mb-2 block font-mono text-xs text-[var(--text-muted)]">
                {t("postForm.optionsLabel")}
              </label>
              <div className="flex flex-col gap-2">
                {options.map((opt, i) => (
                  <div key={i} className="flex items-center gap-2">
                    <Input
                      name={`option-${i + 1}`}
                      autoComplete="off"
                      value={opt}
                      onChange={(e) => updateOption(i, e.target.value)}
                      maxLength={120}
                      placeholder={t("postForm.optionPlaceholder", { n: i + 1 })}
                    />
                    {options.length > 2 && (
                      <button
                        type="button"
                        onClick={() => setOptions((prev) => prev.filter((_, idx) => idx !== i))}
                        aria-label={t("postForm.removeOption")}
                        className="shrink-0 border border-[var(--border)] bg-[var(--surface)] p-1.5 text-[var(--text-muted)] hover:text-[var(--text)] rounded-[var(--radius-button)]"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                ))}
              </div>
              {options.length < MAX_OPTIONS && (
                <button
                  type="button"
                  onClick={() => setOptions((prev) => [...prev, ""])}
                  className="mt-2 inline-flex items-center gap-1 font-mono text-xs text-[var(--primary)] hover:underline"
                >
                  <Plus className="h-3.5 w-3.5" /> {t("postForm.addOption")}
                </button>
              )}
              <label className="mt-3 flex cursor-pointer items-center gap-2 font-mono text-xs">
                <input
                  type="checkbox"
                  name="pollMulti"
                  checked={pollMulti}
                  onChange={(e) => setPollMulti(e.target.checked)}
                  className="h-3.5 w-3.5 accent-[var(--primary)]"
                />
                {t("postForm.multiLabel")}
              </label>
            </div>
          )}

          {isOptions && isEditing && (
            <p className="font-mono text-[11px] text-[var(--text-muted)]">
              {t("postForm.optionsLocked")}
            </p>
          )}

          {/* Capacity — attendance poll only, on create and edit. */}
          {isAttendance && (
            <div className="border border-dashed border-[var(--border)] p-3 rounded-[var(--radius-inner)]">
              <label className="mb-2 block font-mono text-xs text-[var(--text-muted)]">
                {isCercoTeam ? t("postForm.capCercoLabel") : t("postForm.capSpotsLabel")}
              </label>
              {isCercoTeam ? (
                <div className="flex gap-2">
                  {CERCO_TEAM_CHOICES.map((n) => (
                    <button
                      key={n}
                      type="button"
                      onClick={() => setCercoMax(n)}
                      disabled={n < minParticipants}
                      aria-pressed={cercoMax === n}
                      className={cn(chipClass(cercoMax === n), n < minParticipants && "opacity-40")}
                    >
                      {n}
                    </button>
                  ))}
                </div>
              ) : (
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setCapMode("unlimited")}
                    aria-pressed={capMode === "unlimited"}
                    className={chipClass(capMode === "unlimited")}
                  >
                    {t("postForm.unlimited")}
                  </button>
                  <button
                    type="button"
                    onClick={() => setCapMode("custom")}
                    aria-pressed={capMode === "custom"}
                    className={chipClass(capMode === "custom")}
                  >
                    {t("postForm.number")}
                  </button>
                  {capMode === "custom" && (
                    <Input
                      name="maxParticipants"
                      autoComplete="off"
                      type="number"
                      min={Math.max(1, minParticipants)}
                      max={500}
                      value={customMax}
                      onChange={(e) => setCustomMax(Math.max(1, Number(e.target.value) || 1))}
                      className="w-24"
                      aria-label={t("postForm.maxAria")}
                    />
                  )}
                </div>
              )}
              {minParticipants > 0 && (
                <p className="mt-2 font-mono text-[11px] text-[var(--text-muted)]">
                  {t("postForm.alreadyN", { n: minParticipants })}
                </p>
              )}
              {!isEditing && (
                <label className="mt-3 flex cursor-pointer items-center gap-2 font-mono text-xs">
                  <input
                    type="checkbox"
                    name="participate"
                    checked={participate}
                    onChange={(e) => setParticipate(e.target.checked)}
                    className="h-3.5 w-3.5 accent-[var(--primary)]"
                  />
                  {t("postForm.participateLabel")}
                </label>
              )}
            </div>
          )}

          {/* Who sees the names — fixed once published. */}
          {!isEditing && (
            <div>
              <label className="flex cursor-pointer items-center gap-2 font-mono text-xs">
                <input
                  type="checkbox"
                  name="pollPublic"
                  checked={pollPublic}
                  onChange={(e) => setPollPublic(e.target.checked)}
                  className="h-3.5 w-3.5 accent-[var(--primary)]"
                />
                {t("postForm.publicLabel")}
              </label>
              <p className="mt-1 font-mono text-[11px] text-[var(--text-muted)]">
                {pollPublic ? t("postForm.publicOnHint") : t("postForm.publicOffHint")}
              </p>
            </div>
          )}
    </>
  );
}
