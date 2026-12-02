export const API = import.meta.env.VITE_API_URL || "/api/v1";
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}
export async function api<T = any>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  const csrf = document.cookie
    .split("; ")
    .find((x) => x.startsWith("csrf_token="))
    ?.split("=")
    .slice(1)
    .join("=");
  if (csrf) headers.set("X-CSRF-Token", decodeURIComponent(csrf));
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
  if (!response.ok) {
    const data = await response
      .json()
      .catch(() => ({ detail: response.statusText }));
    throw new ApiError(
      response.status,
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail ?? data),
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
export const post = <T = any>(path: string, body?: unknown) =>
  api<T>(path, {
    method: "POST",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
export const patch = <T = any>(path: string, body: unknown) =>
  api<T>(path, { method: "PATCH", body: JSON.stringify(body) });
export const remove = (path: string) => api(path, { method: "DELETE" });
export interface Collection<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
export interface User {
  id: string;
  name: string;
  email: string;
  role: string;
  preferences?: {
    rag?: boolean;
    enhance?: boolean;
    size?: string;
    style?: string;
    theme?: string;
  };
}
export interface KnowledgeBase {
  id: string;
  name: string;
  description: string;
  created_at: string;
}
export interface DocumentRecord {
  id: string;
  original_filename: string;
  processing_status: string;
  processing_error?: string;
  chunk_count: number;
  indexed_at?: string;
  extracted_text?: string;
  chunks?: Source[];
}
export interface Source {
  id?: string;
  chunk_id?: string;
  text_content?: string;
  text?: string;
  source_snapshot?: any;
  similarity_score?: number;
  score?: number;
  metadata?: any;
  document_id?: string;
}
export interface ImageRecord {
  id: string;
  width: number;
  height: number;
  favorite?: boolean;
  generation_job_id: string;
}
export interface Job {
  id: string;
  status: string;
  original_prompt: string;
  transcribed_text?: string;
  enhanced_prompt?: string;
  error_message?: string;
  created_at: string;
  completed_at?: string;
  started_at?: string;
  model_name?: string;
  selected_provider?: string;
  generation_mode?: string;
  images?: ImageRecord[];
  configuration?: any;
  sources?: Source[];
}
export const imageUrl = (id: string, download = false) =>
  `${API}/images/${id}${download ? "/download" : ""}`;
