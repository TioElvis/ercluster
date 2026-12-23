/** Bilingual UI strings (Italian/romanesco and English), one file per feature.
 * Looked up by dot-path through `t()`; `{var}` tokens are interpolated. */

import { en } from "./en";
import { it } from "./it";

export type Lang = "it" | "en";

export const LANGS: { id: Lang; label: string }[] = [
  { id: "it", label: "Italiano" },
  { id: "en", label: "English" },
];

export const messages = { it, en };
