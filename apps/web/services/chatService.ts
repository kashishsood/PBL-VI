import apiClient from "@/lib/api";
import type {
  Chat, ChatHistoryResponse, ChatListResponse,
  Message, SearchResponse, SourceChunk, StreamChunk,
} from "@/types";

export const chatService = {
  async createChat(data: {
    title?: string;
    paper_ids: string[];
    mode?: string;
  }): Promise<Chat> {
    const res = await apiClient.post<Chat>("/chats", data);
    return res.data;
  },

  async listChats(page = 1, pageSize = 30): Promise<ChatListResponse> {
    const res = await apiClient.get<ChatListResponse>("/chats", {
      params: { page, page_size: pageSize },
    });
    return res.data;
  },

  async getChat(chatId: string): Promise<ChatHistoryResponse> {
    const res = await apiClient.get<ChatHistoryResponse>(`/chats/${chatId}`);
    return res.data;
  },

  async updateChat(chatId: string, data: { title?: string; is_archived?: boolean }): Promise<Chat> {
    const res = await apiClient.patch<Chat>(`/chats/${chatId}`, data);
    return res.data;
  },

  async deleteChat(chatId: string): Promise<void> {
    await apiClient.delete(`/chats/${chatId}`);
  },

  async sendMessage(chatId: string, content: string): Promise<Message> {
    const res = await apiClient.post<Message>(`/chats/${chatId}/messages`, { content });
    return res.data;
  },

  /**
   * Stream a message response using SSE.
   * Calls onToken for each streamed token, onSources when sources arrive,
   * and onDone when complete.
   */
  async streamMessage(
    chatId: string,
    content: string,
    callbacks: {
      onToken: (token: string) => void;
      onSources: (sources: SourceChunk[]) => void;
      onDone: (messageId: string) => void;
      onError: (error: string) => void;
    }
  ): Promise<void> {
    const token = localStorage.getItem("access_token");
    const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

    const response = await fetch(`${apiBase}/chats/${chatId}/messages/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ content }),
    });

    if (!response.ok) {
      callbacks.onError(`HTTP ${response.status}`);
      return;
    }

    const reader = response.body?.getReader();
    const decoder = new TextDecoder();
    if (!reader) return;

    let buffer = "";
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() ?? "";

      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        const jsonStr = line.slice(6).trim();
        if (!jsonStr) continue;

        try {
          const chunk: StreamChunk = JSON.parse(jsonStr);
          if (chunk.type === "token" && chunk.content) {
            callbacks.onToken(chunk.content);
          } else if (chunk.type === "sources" && chunk.sources) {
            callbacks.onSources(chunk.sources);
          } else if (chunk.type === "done" && chunk.message_id) {
            callbacks.onDone(chunk.message_id);
          } else if (chunk.type === "error" && chunk.error) {
            callbacks.onError(chunk.error);
          }
        } catch {
          // Ignore malformed chunks
        }
      }
    }
  },

  async semanticSearch(data: {
    query: string;
    paper_ids?: string[];
    top_k?: number;
    threshold?: number;
  }): Promise<SearchResponse> {
    const res = await apiClient.post<SearchResponse>("/search", data);
    return res.data;
  },

  async generateLiteratureReview(data: {
    paper_ids: string[];
    focus_topic?: string;
  }): Promise<{ literature_review: string; paper_count: number }> {
    const res = await apiClient.post("/research/literature-review", data);
    return res.data;
  },

  async comparePapers(data: {
    paper_ids: string[];
    aspects?: string[];
  }): Promise<{ comparison: string; paper_count: number }> {
    const res = await apiClient.post("/research/compare", data);
    return res.data;
  },

  async generateResearchQuestions(data: {
    paper_id: string;
    count?: number;
  }): Promise<{ questions: string; paper_id: string; paper_title: string }> {
    const res = await apiClient.post("/research/questions", data);
    return res.data;
  },
};
