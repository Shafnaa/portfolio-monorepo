import { useEffect, useState } from "react"
import { createFileRoute } from "@tanstack/react-router"

import { PostCard } from "#/components/posts/post-card"
import { Button } from "#/components/ui/button"
import { Skeleton } from "#/components/ui/skeleton"
import { listBlogs } from "#/lib/api/blogs"
import type { FeaturedPost } from "#/lib/api/blogs"

export const Route = createFileRoute("/posts")({ component: PostsPage })

type LoadStatus = "loading" | "success" | "error"

function PostsPage() {
  const [posts, setPosts] = useState<FeaturedPost[]>([])
  const [status, setStatus] = useState<LoadStatus>("loading")
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true

    const load = async () => {
      setStatus("loading")
      setError(null)

      try {
        const response = await listBlogs()
        if (!active) return
        setPosts(response.items)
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
          <ul className="grid list-none gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {posts.map((post, index) => (
              <li key={post.id ?? `${post.url}-${index}`}>
                <PostCard post={post} />
              </li>
            ))}
          </ul>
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
