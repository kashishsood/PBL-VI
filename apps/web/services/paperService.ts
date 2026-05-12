import apiClient from "@/lib/api";
import type {
  Citation, Paper, PaperListResponse,
  ProcessingStatus, Summary,
} from "@/types";

export const paperService = {
  async upload(file: File, title?: string): Promise<{ paper_id: string; status: string }> {
    const form = new FormData();
    form.append("file", file);
    if (title) form.append("title", title);
    const res = await apiClient.post("/papers/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return res.data;
  },

  async list(page = 1, pageSize = 20, status?: string): Promise<PaperListResponse> {
    const params: Record<string, unknown> = { page, page_size: pageSize };
    if (status) params.status = status;
    const res = await apiClient.get<PaperListResponse>("/papers", { params });
    return res.data;
  },

  async get(paperId: string): Promise<Paper> {
    const res = await apiClient.get<Paper>(`/papers/${paperId}`);
    return res.data;
  },

  async getStatus(paperId: string): Promise<ProcessingStatus> {
    const res = await apiClient.get<ProcessingStatus>(`/papers/${paperId}/status`);
    return res.data;
  },

  async getSummary(paperId: string, type = "full"): Promise<Summary> {
    const res = await apiClient.get<Summary>(`/papers/${paperId}/summary`, {
      params: { summary_type: type },
    });
    return res.data;
  },

  async getCitations(paperId: string): Promise<Citation[]> {
    const res = await apiClient.get<Citation[]>(`/papers/${paperId}/citations`);
    return res.data;
  },

  async update(paperId: string, data: Partial<Paper>): Promise<Paper> {
    const res = await apiClient.patch<Paper>(`/papers/${paperId}`, data);
    return res.data;
  },

  async delete(paperId: string): Promise<void> {
    await apiClient.delete(`/papers/${paperId}`);
  },
};
