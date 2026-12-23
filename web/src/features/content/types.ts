export type ContentSection = "material" | "archive";

export type ContentKind = "text" | "image" | "pdf" | "other";

export interface ContentEntry {
  path: string; // e.g. "exam02/help.md"
  name: string; // e.g. "help.md"
  folder: string; // parent folder relative to the section root ("" at root)
  size: number;
  kind: ContentKind;
  mime: string;
}

export interface ContentList {
  section: ContentSection;
  entries: ContentEntry[];
  folders: string[]; // every folder path, including empty (.gitkeep-only) ones
  deletable: string[]; // files you may delete or replace
  deletable_folders: string[]; // folders you may delete
}

export interface ContentFile {
  path: string;
  name: string;
  content: string;
}

export interface ContentStatus {
  can_archive: boolean; // special user: may upload to the archive
  max_upload_mb: number; // largest file accepted by an upload (MiB)
}

export interface ContributeResult {
  url: string;
  action: "created" | "updated";
}
