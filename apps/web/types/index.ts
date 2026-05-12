// ── User ──────────────────────────────────────────────────────────────────────

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string | null;
  avatar_url: string | null;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

// ── Paper ─────────────────────────────────────────────────────────────────────

export type PaperStatus = "pending" | "processing" | "ready" | "failed";

export interface Paper {
  id: string;
  owner_id: string;
  title: string;
  authors: string | null;
  abstract: string | null;
  filename: string;
  file_size: number;
  page_count: number;
  word_count: number;
  status: PaperStatus;
  year: number | null;
  doi: string | null;
  journal: string | null;
  keywords: string[] | null;
  is_public: boolean;
  created_at: string;
  updated_at: string;
}

export interface PaperListResponse {
  papers: Paper[];
  total: number;
  page: number;
  page_size: number;
}

export interface ProcessingStatus {
  paper_id: string;
  status: PaperStatus;
  progress: number;
  message: string;
}

export interface Summary {
  id: string;
  paper_id: string;
  summary_type: string;
  content: string;
  key_findings: string[] | null;
  methodology: string | null;
  contributions: string[] | null;
  created_at: string;
}

export interface Citation {
  id: string;
  paper_id: string;
  raw_text: string;
  authors: string | null;
  title: string | null;
  year: number | null;
  journal: string | null;
  doi: string | null;
  citation_index: number;
}

// ── Chat ──────────────────────────────────────────────────────────────────────

export interface SourceChunk {
  chunk_id: string;
  paper_id: string;
  paper_title: string;
  content: string;
  page_number: number | null;
  section_title: string | null;
  similarity_score: number;
}

export interface Message {
  id: string;
  chat_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  sources: SourceChunk[] | null;
  confidence: number | null;
  used_rag: boolean;
  created_at: string;
}

export interface Chat {
  id: string;
  owner_id: string;
  title: string;
  paper_ids: string[] | null;
  mode: "single" | "multi" | "search";
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

export interface ChatHistoryResponse {
  chat: Chat;
  messages: Message[];
}

export interface ChatListResponse {
  chats: Chat[];
  total: number;
}

// ── Search ────────────────────────────────────────────────────────────────────

export interface SearchResult {
  chunk_id: string;
  paper_id: string;
  paper_title: string;
  content: string;
  page_number: number | null;
  section_title: string | null;
  similarity_score: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  total: number;
}

// ── Streaming ─────────────────────────────────────────────────────────────────

export type StreamChunkType = "sources" | "token" | "done" | "error";

export interface StreamChunk {
  type: StreamChunkType;
  content?: string;
  sources?: SourceChunk[];
  message_id?: string;
  error?: string;
}

// ── UI State ──────────────────────────────────────────────────────────────────

export interface UploadingFile {
  id: string;
  file: File;
  progress: number;
  status: "uploading" | "processing" | "done" | "error";
  paperId?: string;
  error?: string;
}
