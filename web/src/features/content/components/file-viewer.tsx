"use client";

import * as React from "react";
import dynamic from "next/dynamic";
import { Download, ExternalLink, Trash2 } from "lucide-react";

import { contentApi } from "@/features/content/api";
import type { ContentEntry, ContentFile, ContentSection } from "@/features/content/types";
import { ApiError } from "@/shared/lib/api";
import { Button } from "@/shared/ui/button";
import { Skeleton } from "@/shared/ui/skeleton";
import { useI18n } from "@/shared/providers/i18n-provider";

// react-markdown + remark-gfm are heavy and only needed to read a .md file.
const MarkdownView = dynamic(() => import("./markdown-view").then((m) => m.MarkdownView), {
  ssr: false,
  loading: () => <Skeleton className="h-40 w-full" />,
});

/** The open file. Text renders as plain text or Markdown (XSS-safe), images and
 * PDFs inline; every file can be downloaded. Give it `key={path}`: it loads
 * once, so a slow file never lands under another one's name. */
export function FileViewer({
  section,
  selected,
  canDelete,
  onDelete,
}: {
  section: ContentSection;
  selected: ContentEntry | null;
  canDelete: boolean;
  onDelete: () => void;
}) {
  const { t } = useI18n();
  // Markdown files render formatted by default; this flips to the raw source.
  const [showSource, setShowSource] = React.useState(false);
  const [file, setFile] = React.useState<ContentFile | null>(null);
  const [fileError, setFileError] = React.useState<string | null>(null);
  const isMarkdown = selected?.kind === "text" && /\.(md|markdown)$/i.test(selected.name);
  const textPath = selected?.kind === "text" ? selected.path : null;
  const loadingFile = textPath != null && !file && !fileError;

  React.useEffect(() => {
    if (textPath == null) return;
    let active = true;
    contentApi
      .read(section, textPath)
      .then((f) => active && setFile(f))
      .catch(
        (e) => active && setFileError(e instanceof ApiError ? e.message : t("content.error")),
      );
    return () => {
      active = false;
    };
  }, [section, textPath, t]);

  return (
    <>
            {!selected && (
              <p className="font-mono text-sm text-[var(--text-muted)]">{t("content.pick")}</p>
            )}

            {selected && (
              <div className="flex flex-col gap-3">
                <div className="flex flex-wrap gap-2">
                  <Button asChild size="sm">
                    <a href={contentApi.fileUrl(section, selected.path, true)}>
                      <Download className="h-4 w-4" /> {t("content.download")}
                    </a>
                  </Button>
                  {canDelete && (
                    <Button
                      size="sm"
                      variant="danger"
                      onClick={onDelete}
                    >
                      <Trash2 className="h-4 w-4" /> {t("common.delete")}
                    </Button>
                  )}
                  {isMarkdown && (
                    <Button
                      size="sm"
                      variant="outline"
                      aria-pressed={showSource}
                      onClick={() => setShowSource((v) => !v)}
                    >
                      {showSource ? t("content.viewPreview") : t("content.viewSource")}
                    </Button>
                  )}
                  {selected.kind !== "text" && (
                    <Button asChild size="sm" variant="outline">
                      <a
                        href={contentApi.fileUrl(section, selected.path)}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        <ExternalLink className="h-4 w-4" /> {t("content.openTab")}
                      </a>
                    </Button>
                  )}
                </div>

                {selected.kind === "text" &&
                  (loadingFile ? (
                    <Skeleton className="h-40 w-full" />
                  ) : fileError ? (
                    <p className="font-mono text-sm text-[var(--primary)]" role="alert">
                      {fileError}
                    </p>
                  ) : file ? (
                    isMarkdown && !showSource ? (
                      <MarkdownView source={file.content} section={section} />
                    ) : (
                      <pre className="overflow-x-auto whitespace-pre-wrap break-words border border-[var(--border-subtle)] bg-[var(--surface-sunken)] p-3 font-mono text-sm leading-relaxed rounded-[var(--radius-inner)]">
                        {file.content}
                      </pre>
                    )
                  ) : null)}

                {selected.kind === "image" && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={contentApi.fileUrl(section, selected.path)}
                    alt={selected.name}
                    className="max-w-full border border-[var(--border)] bg-[var(--surface-2)] rounded-[var(--radius-inner)]"
                  />
                )}

                {selected.kind === "pdf" && (
                  <iframe
                    src={contentApi.fileUrl(section, selected.path)}
                    title={selected.name}
                    className="h-[70vh] w-full border border-[var(--border)] bg-[var(--surface-2)] rounded-[var(--radius-inner)]"
                  />
                )}

                {selected.kind === "other" && (
                  <p className="border border-dashed border-[var(--border)] p-4 text-center font-mono text-sm text-[var(--text-muted)] rounded-[var(--radius-inner)]">
                    {t("content.noPreview")}
                  </p>
                )}
              </div>
            )}
    </>
  );
}
