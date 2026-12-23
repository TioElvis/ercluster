import type { ContentEntry } from "./types";

export interface TreeNode {
  name: string;
  path: string;
  folders: TreeNode[];
  files: ContentEntry[];
}

/** Build a nested folder tree from the flat listing. `.gitkeep`-only folders
 * come from `folders` and have no files, so they never inflate file counts. */
export function buildTree(folders: string[], entries: ContentEntry[]): TreeNode {
  const root: TreeNode = { name: "", path: "", folders: [], files: [] };
  const index = new Map<string, TreeNode>([["", root]]);
  const ensure = (path: string): TreeNode => {
    const hit = index.get(path);
    if (hit) return hit;
    const cut = path.lastIndexOf("/");
    const parent = ensure(cut === -1 ? "" : path.slice(0, cut));
    const node: TreeNode = { name: path.slice(cut + 1), path, folders: [], files: [] };
    parent.folders.push(node);
    index.set(path, node);
    return node;
  };
  for (const f of folders) if (f) ensure(f);
  for (const e of entries) ensure(e.folder).files.push(e);
  const sort = (n: TreeNode) => {
    n.folders.sort((a, b) => a.name.localeCompare(b.name));
    n.files.sort((a, b) => a.name.localeCompare(b.name));
    n.folders.forEach(sort);
  };
  sort(root);
  return root;
}

export function countFiles(n: TreeNode): number {
  return n.files.length + n.folders.reduce((acc, f) => acc + countFiles(f), 0);
}
