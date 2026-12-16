import { createFileRoute } from "@tanstack/react-router"

export const Route = createFileRoute("/posts")({ component: PostsPage })

function PostsPage() {
  return (
    <div className="flex flex-1 flex-col gap-2 p-6">
      <h1 className="text-2xl font-semibold">Posts</h1>
      <p className="text-muted-foreground">
        Curated posts will appear here.
      </p>
    </div>
  )
}
