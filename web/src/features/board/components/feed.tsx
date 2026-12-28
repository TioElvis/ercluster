"use client";

import * as React from "react";
import { ListFilter, Plus, Search, X } from "lucide-react";

import { useFeed } from "@/features/board/use-feed";
import type { Post } from "@/features/board/types";
import { SectionHeading } from "@/shared/layout/section-heading";
import { Button } from "@/shared/ui/button";
import { ConfirmDialog } from "@/shared/ui/confirm-dialog";
import { Dialog, DialogContent } from "@/shared/ui/dialog";
import { Input } from "@/shared/ui/input";
import { Skeleton } from "@/shared/ui/skeleton";
import { cn } from "@/shared/lib/utils";
import { useI18n } from "@/shared/providers/i18n-provider";
import { AttendeesDialog } from "./attendees-dialog";
import type { PeopleTarget } from "@/features/board/people";
import { CategoryPills } from "./category-pills";
import { PostCard } from "./post-card";
import { PostFormModal } from "./post-form/post-form-modal";
import { Sidebar } from "./sidebar/sidebar";

export function Feed() {
  const { t } = useI18n();
  const {
    posts,
    categories,
    setCategories,
    toggleCategory,
    pollsOnly,
    setPollsOnly,
    search,
    setSearch,
    q,
    loading,
    loadingMore,
    hasMore,
    error,
    load,
    sentinelRef,
    openPost,
    openNewPostPage,
    handleLike,
    handleRsvp,
    handlePoll,
    submitPost,
    deletePost,
  } = useFeed();

  const [formOpen, setFormOpen] = React.useState(false);
  const [editing, setEditing] = React.useState<Post | null>(null);
  const [people, setPeople] = React.useState<PeopleTarget | null>(null);
  const [pendingDelete, setPendingDelete] = React.useState<Post | null>(null);
  const [filtersOpen, setFiltersOpen] = React.useState(false);
  const filtering = categories.size > 0 || pollsOnly;

  function openNewPost() {
    setEditing(null);
    setFormOpen(true);
  }

  const categoryFilters = (
    <CategoryPills
      selected={categories}
      onToggle={toggleCategory}
      onClear={() => setCategories(new Set())}
      trailing={
        <button
          type="button"
          aria-pressed={pollsOnly}
          onClick={() => setPollsOnly((v) => !v)}
          className={cn(
            "border px-3 py-1.5 font-mono text-xs transition-colors rounded-[var(--radius-pill)]",
            pollsOnly
              ? "border-[var(--border)] bg-[var(--primary)] text-[var(--primary-fg)] retro-shadow-sm"
              : "border-[var(--border)] bg-[var(--surface)] text-[var(--text-muted)] hover:text-[var(--text)] hover:bg-[var(--surface-2)]",
          )}
        >
          {t("cat.sondaggi")}
        </button>
      }
    />
  );

  return (
    <div className="grid grid-cols-1 gap-6 desktop:grid-cols-[1.6fr_1fr]">
      <section>
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3 compact:hidden">
          <SectionHeading label={t("bacheca.label")} desc={t("bacheca.desc")} />
          <Button onClick={openNewPost}>
            <Plus className="h-4 w-4" /> {t("bacheca.newMessage")}
          </Button>
        </div>

        <div className="mb-3 flex gap-2 compact:mb-4">
          <div className="relative min-w-0 flex-1">
            <Search
              className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--text-muted)]"
              aria-hidden
            />
            <Input
              name="search"
              autoComplete="off"
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t("bacheca.searchPlaceholder")}
              aria-label={t("bacheca.searchPlaceholder")}
              maxLength={64}
              className="pl-8 pr-8"
            />
            {search && (
              <button
                type="button"
                onClick={() => setSearch("")}
                aria-label={t("bacheca.searchClear")}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-[var(--text-muted)] hover:text-[var(--text)]"
              >
                <X className="h-4 w-4" aria-hidden />
              </button>
            )}
          </div>
          <Button
            size="icon"
            className="h-auto w-10 shrink-0 desktop:hidden"
            aria-label={t("bacheca.newMessage")}
            onClick={openNewPostPage}
          >
            <Plus className="h-4 w-4" aria-hidden />
          </Button>
          <Button
            size="icon"
            variant={filtering ? "primary" : "outline"}
            className="h-auto w-10 shrink-0 desktop:hidden"
            aria-label={t("bacheca.filters")}
            aria-pressed={filtering}
            onClick={() => setFiltersOpen(true)}
          >
            <ListFilter className="h-4 w-4" aria-hidden />
          </Button>
        </div>

        <div className="mb-5 compact:hidden">{categoryFilters}</div>

        {loading ? (
          <div className="flex flex-col gap-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-40 w-full" />
            ))}
          </div>
        ) : error ? (
          <div className="window retro-shadow p-6 text-center">
            <p className="font-mono text-sm text-[var(--primary)]">{error}</p>
            <Button variant="outline" size="sm" className="mt-3" onClick={() => void load()}>
              {t("common.retry")}
            </Button>
          </div>
        ) : posts.length === 0 ? (
          <div className="window retro-shadow p-8 text-center">
            <p className="font-display text-lg">
              {q ? t("bacheca.noResultsTitle") : t("bacheca.emptyTitle")}
            </p>
            <p className="mt-1 font-mono text-sm text-[var(--text-muted)]">
              {q ? t("bacheca.noResultsHint") : t("bacheca.emptyHintPost")}
            </p>
          </div>
        ) : (
          <>
            <div className="flex flex-col gap-4">
              {posts.map((post, i) => (
                <PostCard
                  key={post.id}
                  post={post}
                  index={i}
                  onOpen={(p) => openPost(p.id)}
                  onLike={handleLike}
                  onRsvp={handleRsvp}
                  onPoll={handlePoll}
                  onOpenPeople={setPeople}
                  onEdit={(p) => {
                    setEditing(p);
                    setFormOpen(true);
                  }}
                  onDelete={(p) => setPendingDelete(p)}
                />
              ))}
            </div>

            {/* Infinite-scroll sentinel + skeletons while fetching older posts. */}
            <div ref={sentinelRef} aria-hidden className="h-1" />
            {loadingMore && (
              <div className="mt-4 flex flex-col gap-4">
                <Skeleton className="h-28 w-full" />
                <Skeleton className="h-28 w-full" />
              </div>
            )}
            {!hasMore && (
              <p className="mt-6 text-center font-mono text-xs text-[var(--text-muted)]">
                {t("bacheca.endOfFeed")}
              </p>
            )}
          </>
        )}
      </section>

      <Sidebar
        className="compact:hidden"
        onOpenPost={openPost}
        onShowPolls={() => {
          setPollsOnly(true);
          window.scrollTo({ top: 0, behavior: "smooth" });
        }}
      />

      <Dialog open={filtersOpen} onOpenChange={setFiltersOpen}>
        <DialogContent title={t("bacheca.filters")} barTitle={t("bacheca.filtersBar")}>
          {categoryFilters}
        </DialogContent>
      </Dialog>
      <PostFormModal
        open={formOpen}
        onOpenChange={setFormOpen}
        editing={editing}
        onSubmit={(values) => submitPost(values, editing)}
      />
      <AttendeesDialog
        target={people}
        onOpenChange={(open) => !open && setPeople(null)}
      />
      <ConfirmDialog
        open={pendingDelete != null}
        onOpenChange={(open) => !open && setPendingDelete(null)}
        title={t("bacheca.deleteTitle")}
        description={t("bacheca.deleteDesc")}
        confirmLabel={t("bacheca.deleteConfirm")}
        cancelLabel={t("bacheca.deleteCancel")}
        onConfirm={async () => {
          if (pendingDelete) await deletePost(pendingDelete);
        }}
      />
    </div>
  );
}
