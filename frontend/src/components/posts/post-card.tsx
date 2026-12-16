import { ImageIcon } from "lucide-react"

import type { FeaturedPost } from "#/lib/api/blogs"

interface PostCardProps {
  post: FeaturedPost
}

const titleClassName =
  "line-clamp-2 text-lg font-semibold leading-snug text-foreground"

export function PostCard({ post }: PostCardProps) {
  const { title, description, url, thumbnail, platform } = post

  return (
    <article className="flex h-full flex-col overflow-hidden rounded-xl border bg-card text-card-foreground transition-shadow hover:shadow-md">
      {thumbnail ? (
        <img
          src={thumbnail}
          alt={title}
          loading="lazy"
          className="aspect-video w-full object-cover"
        />
      ) : (
        <div className="flex aspect-video w-full items-center justify-center bg-muted text-muted-foreground">
          <ImageIcon className="size-8" aria-hidden="true" />
        </div>
      )}

      <div className="flex flex-1 flex-col gap-2 p-4">
        {platform ? (
          <span className="inline-flex items-center self-start rounded-full bg-secondary px-2.5 py-0.5 text-xs font-medium text-secondary-foreground">
            {platform}
          </span>
        ) : null}

        {url ? (
          <a
            href={url}
            target="_blank"
            rel="noopener noreferrer"
            className={`${titleClassName} hover:underline`}
          >
            {title}
          </a>
        ) : (
          <h3 className={titleClassName}>{title}</h3>
        )}

        {description ? (
          <p className="line-clamp-3 text-sm text-muted-foreground">
            {description}
          </p>
        ) : null}
      </div>
    </article>
  )
}
