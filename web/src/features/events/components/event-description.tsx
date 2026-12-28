"use client";

import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

const MAX_URL_LABEL = 40;

/** Label of a bare URL: no protocol, cut off when too long to read. */
function shortUrl(url: string): string {
  const bare = url.replace(/^https?:\/\/(www\.)?/i, "").replace(/\/$/, "");
  return bare.length > MAX_URL_LABEL ? `${bare.slice(0, MAX_URL_LABEL - 1)}…` : bare;
}

const components: Components = {
  a({ href, children }) {
    if (!href || !/^(https?:|mailto:)/i.test(href)) return <span>{children}</span>;
    // A bare URL is its own label; a written label stays as it is.
    const label = typeof children === "string" && /^(https?:\/\/|www\.)/i.test(children);
    return (
      <a
        href={href}
        title={href}
        target="_blank"
        rel="noopener noreferrer nofollow"
        className="text-[var(--primary)] underline underline-offset-2 hover:opacity-80"
      >
        {label ? shortUrl(href) : children}
      </a>
    );
  },
  // No requests to third-party hosts.
  img: ({ alt }) => <span className="text-[var(--text-muted)]">{alt}</span>,
};

/** An intra event description. Raw HTML is never rendered. Single line breaks
 * are kept, as the authors write one item per line. */
export function EventDescription({ source }: { source: string }) {
  return (
    <div className="flex flex-col gap-3 break-words text-sm leading-relaxed [&_br]:hidden [&_h1]:font-display [&_h1]:font-bold [&_h2]:font-display [&_h2]:font-bold [&_h3]:font-display [&_h3]:font-bold [&_li]:whitespace-pre-line [&_ol]:list-decimal [&_ol]:pl-5 [&_p]:whitespace-pre-line [&_ul]:list-disc [&_ul]:pl-5">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {source}
      </ReactMarkdown>
    </div>
  );
}
