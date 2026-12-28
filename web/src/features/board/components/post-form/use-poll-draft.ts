"use client";

import * as React from "react";

import type { PollMode, Post } from "@/features/board/types";

/** The poll settings being written in the post form. */
export function usePollDraft() {
  const [cercoMax, setCercoMax] = React.useState(2);
  const [capMode, setCapMode] = React.useState<"unlimited" | "custom">("unlimited");
  const [customMax, setCustomMax] = React.useState(5);
  const [pollMode, setPollMode] = React.useState<PollMode>("attendance");
  const [options, setOptions] = React.useState<string[]>(["", ""]);
  const [pollMulti, setPollMulti] = React.useState(false);
  const [pollPublic, setPollPublic] = React.useState(false);
  const [participate, setParticipate] = React.useState(true);

  const reset = React.useCallback((editing: Post | null) => {
    setCercoMax(editing?.max_participants ?? 2);
    setCapMode(editing?.max_participants == null ? "unlimited" : "custom");
    setCustomMax(editing?.max_participants ?? 5);
    setPollMode(editing?.poll_mode ?? "attendance");
    setPollMulti(editing?.poll_multi ?? false);
    setPollPublic(editing?.poll_public ?? false);
    setOptions(editing?.poll_options?.length ? editing.poll_options.map((o) => o.text) : ["", ""]);
    setParticipate(true);
  }, []);

  return {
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
    reset,
  };
}

export type PollDraft = ReturnType<typeof usePollDraft>;
