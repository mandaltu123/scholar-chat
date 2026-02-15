export interface PaperInfo {
  paper_id: string;
  filename: string;
  status: string;
  error?: string | null;
}

export interface UploadResponse {
  paper_id: string;
  filename: string;
  status: string;
}

export interface ChatRequest {
  paper_id?: string | null;
  message: string;
  top_k: number;
  include_nearby: boolean;
  debug?: boolean;
}

export interface Citation {
  paper_id: string;
  filename: string;
  chunk_id: string;
  page_start?: number | null;
  page_end?: number | null;
  section?: string | null;
  score: number;
}

export interface NearbyItem {
  title: string;
  snippet: string;
  chunk_id: string;
  score: number;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  nearby: NearbyItem[];
  retrieved?: Array<{
    chunk_id: string;
    text: string;
    score: number;
    metadata: Record<string, unknown>;
  }>;
}

export interface SuggestionsResponse {
  paper_id: string;
  suggestions: string[];
}

export interface CodeRequest {
  prompt: string;
  language: string;
}

export interface CodeResponse {
  answer: string;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || "Request failed");
  }
  return (await res.json()) as T;
}

export async function listPapers(): Promise<PaperInfo[]> {
  return request("/api/papers");
}

export async function getPaper(paperId: string): Promise<PaperInfo> {
  return request(`/api/papers/${paperId}`);
}

export async function uploadPaper(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE_URL}/api/papers/upload`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || "Upload failed");
  }
  return (await res.json()) as UploadResponse;
}

export async function reindexPaper(paperId: string): Promise<PaperInfo> {
  return request(`/api/papers/${paperId}/reindex`, { method: "POST" });
}

export async function chat(requestBody: ChatRequest): Promise<ChatResponse> {
  return request("/api/chat", {
    method: "POST",
    body: JSON.stringify(requestBody),
  });
}

export async function getSuggestions(
  paperId: string,
  limit = 6
): Promise<SuggestionsResponse> {
  return request(`/api/papers/${paperId}/suggestions?limit=${limit}`);
}

export async function generateCode(
  body: CodeRequest
): Promise<CodeResponse> {
  return request("/api/code", {
    method: "POST",
    body: JSON.stringify(body),
  });
}
