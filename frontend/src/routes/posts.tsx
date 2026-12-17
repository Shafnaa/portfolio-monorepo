import { useCallback, useEffect, useRef, useState } from "react"
import { createFileRoute } from "@tanstack/react-router"

import { PostCard } from "#/components/posts/post-card"
import { Button } from "#/components/ui/button"
import { Skeleton } from "#/components/ui/skeleton"
import { listBlogs } from "#/lib/api/blogs"
import type { FeaturedPost } from "#/lib/api/blogs"

export const Route = createFileRoute("/posts")({ component: PostsPage })

const PAGE_SIZE = 100

type LoadStatus = "loading" | "success" | "error"

function PostsPage() {
  const [posts, setPosts] = useState<FeaturedPost[]>([])
  const [status, setStatus] = useState<LoadStatus>("loading")
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [hasNext, setHasNext] = useState(false)
  const [isLoadingMore, setIsLoadingMore] = useState(false)
  const [loadMoreError, setLoadMoreError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  const loadingMoreRef = useRef(false)

  useEffect(() => {
    let active = true
    loadingMoreRef.current = false

    const load = async () => {
      setStatus("loading")
      setError(null)
      setLoadMoreError(null)

      try {
        const response = await listBlogs({ page: 1, items_per_page: PAGE_SIZE })
        if (!active) return
        setPosts(response.items)
        setPage(response.page)
        setHasNext(response.has_next)
        setStatus("success")
      } catch (cause) {
        if (!active) return
        setError(cause instanceof Error ? cause.message : "Unable to load posts.")
        setStatus("error")
      }
    }

    void load()

    return () => {
      active = false
    }
  }, [attempt])

  const loadMore = useCallback(async () => {
    if (loadingMoreRef.current || !hasNext) return

    loadingMoreRef.current = true
    setIsLoadingMore(true)
    setLoadMoreError(null)

    try {
      const response = await listBlogs({
        page: page + 1,
        items_per_page: PAGE_SIZE,
      })
      setPosts((current) => {
        const seen = new Set(current.map((post) => post.id ?? post.url))
        const additions = response.items.filter((post) => {
          const key = post.id ?? post.url
          if (seen.has(key)) return false
          seen.add(key)
          return true
        })
        return [...current, ...additions]
      })
      setPage(response.page)
      setHasNext(response.has_next)
    } catch (cause) {
      setLoadMoreError(
        cause instanceof Error ? cause.message : "Unable to load more posts.",
      )
    } finally {
      loadingMoreRef.current = false
      setIsLoadingMore(false)
    }
  }, [hasNext, page])

  return (
    <div className="flex flex-1 flex-col gap-6 p-6">
      <header className="flex flex-col gap-1">
        <h1 className="text-2xl font-semibold">Posts</h1>
        <p className="text-sm text-muted-foreground">
          Curated writing from across the web.
        </p>
      </header>

      <section aria-busy={status === "loading"} className="flex flex-1 flex-col">
        {status === "loading" ? <PostsLoading /> : null}

        {status === "error" ? (
          <div
            role="alert"
            className="flex flex-1 flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-10 text-center"
          >
            <p className="text-base font-medium">We couldn&apos;t load the posts.</p>
            {error ? (
              <p className="text-sm text-muted-foreground">{error}</p>
            ) : null}
            <Button
              variant="outline"
              size="sm"
              className="mt-2"
              onClick={() => setAttempt((value) => value + 1)}
            >
              Try again
            </Button>
          </div>
        ) : null}

        {status === "success" && posts.length === 0 ? (
          <div
            role="status"
            className="flex flex-1 flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-10 text-center"
          >
            <p className="text-base font-medium">No posts yet</p>
            <p className="text-sm text-muted-foreground">
              New curated posts will appear here.
            </p>
          </div>
        ) : null}

        {status === "success" && posts.length > 0 ? (
          <div className="flex flex-col gap-4">
            <p role="status" className="sr-only">
              {posts.length} posts shown
            </p>
            <ul className="grid list-none gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {posts.map((post, index) => (
                <li key={post.id ?? `${post.url}-${index}`}>
                  <PostCard post={post} />
                </li>
              ))}
            </ul>

            {loadMoreError ? (
              <p role="alert" className="text-center text-sm text-destructive">
                {loadMoreError}
              </p>
            ) : null}

            {hasNext ? (
              <div className="flex justify-center">
                <Button
                  variant="outline"
                  onClick={() => void loadMore()}
                  disabled={isLoadingMore}
                  aria-busy={isLoadingMore}
                >
                  {isLoadingMore ? "Loading..." : "Load more"}
                </Button>
              </div>
            ) : null}
          </div>
        ) : null}
      </section>
    </div>
  )
}

function PostsLoading() {
  return (
    <ul
      role="status"
      aria-label="Loading posts"
      className="grid list-none gap-6 sm:grid-cols-2 lg:grid-cols-3"
    >
      {Array.from({ length: 3 }).map((_, index) => (
        <li key={index} className="overflow-hidden rounded-xl border">
          <Skeleton className="aspect-video w-full rounded-none" />
          <div className="flex flex-col gap-2 p-4">
            <Skeleton className="h-4 w-16" />
            <Skeleton className="h-5 w-3/4" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-5/6" />
          </div>
        </li>
      ))}
    </ul>
  )
}
