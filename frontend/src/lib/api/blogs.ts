import { API_BASE_URL } from "../constant";

interface FeaturedPost {
  id: string | null;
  title: string;
  description: string | null;
  url: string;
  thumbnail: string | null;
  platform: string | null;
  featured: boolean;
  sort_order: number | null;
  published_at: string | null;
}

interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  items_per_page: number;
  total_pages: number;
  has_next: boolean;
  has_previous: boolean;
}

interface PaginationParams {
  page?: number;
  items_per_page?: number;
}

const buildQuery = (params: PaginationParams) => {
  const search = new URLSearchParams();
  if (params.page !== undefined) search.set("page", String(params.page));
  if (params.items_per_page !== undefined) {
    search.set("items_per_page", String(params.items_per_page));
  }
  const query = search.toString();
  return query ? `?${query}` : "";
};

const listBlogs = async (
  params: PaginationParams = {},
): Promise<PaginatedResponse<FeaturedPost>> => {
  const response = await fetch(`${API_BASE_URL}/api/v1/blogs${buildQuery(params)}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch blogs: ${response.status}`);
  }
  return (await response.json()) as PaginatedResponse<FeaturedPost>;
};

const getBlog = async (id: string): Promise<FeaturedPost | null> => {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/blogs/${encodeURIComponent(id)}`,
  );
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`Failed to fetch blog ${id}: ${response.status}`);
  }
  return (await response.json()) as FeaturedPost;
};

export { listBlogs, getBlog };
export type { FeaturedPost, PaginatedResponse, PaginationParams };
