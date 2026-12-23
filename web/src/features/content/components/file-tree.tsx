"use client";

import * as React from "react";
import {
  ChevronDown,
  ChevronRight,
  File,
  FileText,
  Folder,
  FolderPlus,
  Image as ImageIcon,
  Trash2,
  Upload,
} from "lucide-react";

import { countFiles, type TreeNode } from "@/features/content/tree";
import type { ContentEntry, ContentKind } from "@/features/content/types";
import { cn } from "@/shared/lib/utils";
import { useI18n } from "@/shared/providers/i18n-provider";

const ICON: Record<ContentKind, typeof File> = {
  text: FileText,
  image: ImageIcon,
  pdf: FileText,
  other: File,
};

/** The folders and files of a section, with the root's and each folder's actions. */
export function FileTree({
  tree,
  showRoot,
  searching,
  selectedPath,
  canContribute,
  deletableFolders,
  onOpen,
  onContribute,
  onDeleteFolder,
}: {
  tree: TreeNode;
  showRoot: boolean;
  /** Searching expands everything, so matches are never hidden. */
  searching: boolean;
  selectedPath: string | undefined;
  canContribute: boolean;
  deletableFolders: ReadonlySet<string>;
  onOpen: (entry: ContentEntry) => void;
  onContribute: (intent: "upload" | "folder", folder: string) => void;
  onDeleteFolder: (path: string) => void;
}) {
  const { t } = useI18n();
  const [collapsed, setCollapsed] = React.useState<ReadonlySet<string>>(new Set());
  const hasAny = tree.files.length > 0 || tree.folders.length > 0;

  const toggle = (path: string) =>
    setCollapsed((prev) => {
      const next = new Set(prev);
      if (next.has(path)) next.delete(path);
      else next.add(path);
      return next;
    });

  const iconBtn =
    "inline-flex h-5 w-5 shrink-0 items-center justify-center text-[var(--text-muted)] transition-colors hover:text-[var(--text)] rounded-[var(--radius-inner)]";

  const renderFolderActions = (path: string, label: string) =>
    canContribute && (
      <span className="ml-auto flex shrink-0 items-center gap-0.5">
        <button
          type="button"
          className={iconBtn}
          title={t("content.uploadIn", { name: label })}
          aria-label={t("content.uploadIn", { name: label })}
          onClick={() => onContribute("upload", path)}
        >
          <Upload className="h-3 w-3" aria-hidden />
        </button>
        <button
          type="button"
          className={iconBtn}
          title={t("content.newFolderIn", { name: label })}
          aria-label={t("content.newFolderIn", { name: label })}
          onClick={() => onContribute("folder", path)}
        >
          <FolderPlus className="h-3 w-3" aria-hidden />
        </button>
      </span>
    );

  const renderFile = (e: ContentEntry) => {
    const Icon = ICON[e.kind];
    return (
      <li key={e.path}>
        <button
          type="button"
          onClick={() => onOpen(e)}
          aria-current={selectedPath === e.path ? "true" : undefined}
          className={cn(
            "flex w-full items-center gap-2 border-l-2 px-2 py-1.5 text-left transition-colors rounded-[var(--radius-inner)]",
            selectedPath === e.path
              ? "border-[var(--primary)] bg-[var(--surface-2)]"
              : "border-transparent hover:bg-[var(--surface-2)]",
          )}
        >
          <Icon className="h-3.5 w-3.5 shrink-0 text-[var(--text-muted)]" aria-hidden />
          <span className="truncate">{e.name}</span>
        </button>
      </li>
    );
  };

  const renderNode = (node: TreeNode): React.ReactNode => {
    const isCollapsed = !searching && collapsed.has(node.path);
    return (
      <li key={node.path}>
        <div className="flex items-center gap-1 text-[11px] text-[var(--text-muted)]">
          <button
            type="button"
            onClick={() => toggle(node.path)}
            aria-expanded={!isCollapsed}
            className="flex min-w-0 items-center gap-1.5 py-1 hover:text-[var(--text)]"
          >
            {isCollapsed ? (
              <ChevronRight className="h-3 w-3 shrink-0" aria-hidden />
            ) : (
              <ChevronDown className="h-3 w-3 shrink-0" aria-hidden />
            )}
            <Folder className="h-3 w-3 shrink-0" aria-hidden />
            <span className="truncate">{node.name}</span>
            <span className="shrink-0 opacity-70">({countFiles(node)})</span>
          </button>
          {renderFolderActions(node.path, node.path)}
          {deletableFolders.has(node.path) && (
            <button
              type="button"
              className={cn(iconBtn, !canContribute && "ml-auto")}
              title={t("delete.folderIn", { name: node.path })}
              aria-label={t("delete.folderIn", { name: node.path })}
              onClick={() => onDeleteFolder(node.path)}
            >
              <Trash2 className="h-3 w-3" aria-hidden />
            </button>
          )}
        </div>
        {!isCollapsed && (
          <ul className="ml-2 flex flex-col border-l border-[var(--border-subtle)] pl-2">
            {node.folders.map(renderNode)}
            {node.files.map(renderFile)}
          </ul>
        )}
      </li>
    );
  };

  return (
    <>
      {showRoot && (
        <div className="mb-1 flex items-center gap-1 text-[11px] text-[var(--text-muted)]">
          <Folder className="h-3 w-3" aria-hidden /> {t("content.root")}
          {renderFolderActions("", t("content.root"))}
        </div>
      )}
      {hasAny && (
        <ul className="flex flex-col">
          {tree.folders.map(renderNode)}
          {tree.files.map(renderFile)}
        </ul>
      )}
    </>
  );
}
