export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface APIResponse<T = unknown> {
  success: boolean;
  message: string;
  detail?: string | { loc?: Array<string | number>; msg?: string; type?: string }[] | null;
  error_code?: string | null;
  data: T | null;
  pagination?: PaginationMeta | null;
}
