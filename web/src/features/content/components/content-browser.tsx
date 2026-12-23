"use client";

import * as React from "react";
import { Search } from "lucide-react";

import { contentApi } from "@/features/content/api";
import { buildTree } from "@/features/content/tree";
import type { ContentEntry, ContentSection, ContentStatus } from "@/features/content/types";
import { SectionHeading } from "@/shared/layout/section-heading";
import { ApiError } from "@/shared/lib/api";
import { Button } from "@/shared/ui/button";
import { Window, WindowBar } from "@/shared/ui/card";
import { Input } from "@/shared/ui/input";
import { Skeleton } from "@/shared/ui/skeleton";
import { useI18n } from "@/shared/providers/i18n-provider";
import { ContributeModal } from "./contribute-modal";
import { DeleteConfirm } from "./delete-confirm";
import { FileTree } from "./file-tree";
import { FileViewer } from "./file-viewer";

/** File browser for Materiale / Archivio, listed from the content repository. */
export function ContentBrowser({
  section,
  labelKey,
  descKey,
  bar,
}: {
  section: ContentSection;
  labelKey: string;
  descKey: string;
  bar: string;
}) {
  const { t } = useI18n();
  const [entries, setEntries] = React.useState<ContentEntry[] | null>(null);
  const [folders, setFolders] = React.useState<string[]>([]);
  // What the server lets this student delete (it enforces it too).
  const [deletable, setDeletable] = React.useState<ReadonlySet<string>>(new Set());
  const [deletableFolders, setDeletableFolders] = React.useState<ReadonlySet<string>>(new Set());
  const [listError, setListError] = React.useState<string | null>(null);
  const [selected, setSelected] = React.useState<ContentEntry | null>(null);
  // Bumped on every click, so that reopening a file reads it again.
  const [opened, setOpened] = React.useState(0);
  const [query, setQuery] = React.useState("");
  const [status, setStatus] = React.useState<ContentStatus | null>(null);
  const [contribute, setContribute] = React.useState<{
    open: boolean;
    intent: "upload" | "folder";
    folder: string;
  }>({ open: false, intent: "upload", folder: "" });

  const [toDelete, setToDelete] = React.useState<{ path: string; folder: boolean } | null>(null);

  const load = React.useCallback(() => {
    return contentApi
      .list(section)
      .then((r) => {
        setEntries(r.entries);
        setFolders(r.folders ?? []);
        setDeletable(new Set(r.deletable));
        setDeletableFolders(new Set(r.deletable_folders));
        setListError(null);
      })
      .catch((e) => {
        setListError(e instanceof ApiError ? e.message : t("content.listError"));
      });
  }, [section, t]);

  React.useEffect(() => {
    void load();
  }, [load]);

  // Who may upload, and how much.
  React.useEffect(() => {
    let cancelled = false;
    contentApi
      .status()
      .then((s) => {
        if (!cancelled) setStatus(s);
      })
      .catch(() => {
        /* without it the upload buttons stay hidden */
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function open(entry: ContentEntry) {
    setSelected(entry);
    setOpened((n) => n + 1);
  }

  const query_ = query.trim().toLowerCase();
  const tree = React.useMemo(() => {
    const q = query_;
    const list = (entries ?? []).filter(
      (e) =>
        !q ||
        e.name.toLowerCase().includes(q) ||
        e.folder.toLowerCase().includes(q) ||
        e.path.toLowerCase().includes(q),
    );
    // While searching, show only folders that lead to a match (no empty ones).
    return buildTree(q ? [] : folders, list);
  }, [entries, folders, query_]);
  const existingPaths = React.useMemo(
    () => new Set((entries ?? []).map((e) => e.path)),
    [entries],
  );
  const canContribute = !!status && (section === "material" || status.can_archive);
  const hasAny = tree.files.length > 0 || tree.folders.length > 0;

  return (
    <section>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3 compact:justify-end">
        <SectionHeading label={t(labelKey)} desc={t(descKey)} />
        {canContribute && (
          <Button
            size="sm"
            onClick={() => setContribute({ open: true, intent: "upload", folder: "" })}
          >
            {t("content.contribute")}
          </Button>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 desktop:grid-cols-[minmax(0,320px)_1fr]">
        {/* File list */}
        <Window className="retro-shadow self-start">
          <WindowBar title={bar} />
          <div className="p-3 font-mono text-sm">
            {entries && entries.length > 0 && (
              <div className="relative mb-3">
                <Search
                  className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]"
                  aria-hidden
                />
                <Input
                  name="search"
                  autoComplete="off"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder={t("content.search")}
                  aria-label={t("content.search")}
                  className="pl-7"
                />
              </div>
            )}
            {entries === null && !listError && (
              <>
                <Skeleton className="mb-2 h-8 w-full" />
                <Skeleton className="h-8 w-full" />
              </>
            )}
            {listError && <p className="text-[var(--primary)]">{listError}</p>}
            {entries && !hasAny && !query_ && (
              <p className="text-xs text-[var(--text-muted)]">{t("content.empty")}</p>
            )}
            {entries && (
              <FileTree
                tree={tree}
                showRoot={hasAny || canContribute}
                searching={!!query_}
                selectedPath={selected?.path}
                canContribute={canContribute}
                deletableFolders={deletableFolders}
                onOpen={open}
                onContribute={(intent, folder) => setContribute({ open: true, intent, folder })}
                onDeleteFolder={(path) => setToDelete({ path, folder: true })}
              />
            )}
            {entries && entries.length > 0 && !hasAny && query_ && (
              <p className="text-xs text-[var(--text-muted)]">{t("content.noMatch")}</p>
            )}
          </div>
        </Window>

        {/* Viewer */}
        <Window className="retro-shadow self-start">
          <WindowBar title={selected?.path ?? "—"} />
          <div className="p-4">
            <FileViewer
              key={`${selected?.path}#${opened}`}
              section={section}
              selected={selected}
              canDelete={!!selected && deletable.has(selected.path)}
              onDelete={() => selected && setToDelete({ path: selected.path, folder: false })}
            />
          </div>
        </Window>
      </div>

      <DeleteConfirm
        target={toDelete}
        section={section}
        onClose={() => setToDelete(null)}
        onDeleted={() => {
          // Drop the open file if it (or its folder) just went away.
          if (
            toDelete &&
            selected &&
            (toDelete.folder
              ? selected.path.startsWith(`${toDelete.path}/`)
              : selected.path === toDelete.path)
          ) {
            setSelected(null);
          }
          void load();
        }}
      />

      <ContributeModal
        open={contribute.open}
        onOpenChange={(o) => setContribute((c) => ({ ...c, open: o }))}
        section={section}
        intent={contribute.intent}
        initialFolder={contribute.folder}
        folders={folders}
        existingPaths={existingPaths}
        replaceablePaths={section === "material" ? deletable : existingPaths}
        maxUploadMb={status?.max_upload_mb}
        onDone={() => void load()}
      />
    </section>
  );
}
