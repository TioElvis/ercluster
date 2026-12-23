import { apiUrl, request } from "@/shared/lib/api";
import type {
  ContentFile,
  ContentList,
  ContentSection,
  ContentStatus,
  ContributeResult,
} from "./types";

export const contentApi = {
  status: () => request<ContentStatus>("/content/status"),
  // no-store: listing and text must reflect a just-made commit.
  list: (section: ContentSection) =>
    request<ContentList>(`/content/${section}`, { cache: "no-store" }),
  read: (section: ContentSection, path: string) =>
    request<ContentFile>(`/content/${section}/raw?path=${encodeURIComponent(path)}`, {
      cache: "no-store",
    }),
  /** Absolute URL to stream a file (any type). `download` forces a download;
   * otherwise images and PDFs are served inline for in-page rendering. */
  fileUrl: (section: ContentSection, path: string, download = false) =>
    apiUrl(
      `/content/${section}/file?path=${encodeURIComponent(path)}` +
        (download ? "&download=1" : ""),
    ),
  /** Delete a file, or a whole folder (one commit). */
  remove: (body: { section: ContentSection; path: string; folder?: boolean }) =>
    request<{ url: string; action: "deleted" }>("/content/delete", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  /** Commit a file (or, with `create_folder`, an empty folder). */
  contribute: (body: {
    section: ContentSection;
    path: string;
    content?: string;
    encoding?: "utf-8" | "base64";
    message?: string | null;
    create_folder?: boolean;
  }) =>
    request<ContributeResult>("/content/contribute", {
      method: "POST",
      body: JSON.stringify(body),
    }),
};
