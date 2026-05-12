import apiClient from "@/lib/api";
import type { AuthTokens, User } from "@/types";

export const authService = {
  async register(data: {
    email: string;
    username: string;
    password: string;
    full_name?: string;
  }): Promise<User> {
    const res = await apiClient.post<User>("/auth/register", data);
    return res.data;
  },

  async login(email: string, password: string): Promise<AuthTokens> {
    const res = await apiClient.post<AuthTokens>("/auth/login", { email, password });
    localStorage.setItem("access_token", res.data.access_token);
    localStorage.setItem("refresh_token", res.data.refresh_token);
    return res.data;
  },

  async getMe(): Promise<User> {
    const res = await apiClient.get<User>("/auth/me");
    return res.data;
  },

  async updateMe(data: { full_name?: string; avatar_url?: string }): Promise<User> {
    const res = await apiClient.patch<User>("/auth/me", data);
    return res.data;
  },

  logout() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
  },
};
