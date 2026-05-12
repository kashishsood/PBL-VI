/**
 * Zustand store for chat UI state.
 */
import { create } from "zustand";
import type { Chat, Message, SourceChunk } from "@/types";

interface ChatState {
  activeChat: Chat | null;
  messages: Message[];
  isStreaming: boolean;
  streamingContent: string;
  streamingSources: SourceChunk[];
  selectedPaperIds: string[];

  setActiveChat: (chat: Chat | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  appendStreamToken: (token: string) => void;
  setStreamingSources: (sources: SourceChunk[]) => void;
  setIsStreaming: (v: boolean) => void;
  clearStreaming: () => void;
  setSelectedPaperIds: (ids: string[]) => void;
}

export const useChatStore = create<ChatState>((set) => ({
  activeChat: null,
  messages: [],
  isStreaming: false,
  streamingContent: "",
  streamingSources: [],
  selectedPaperIds: [],

  setActiveChat: (chat) => set({ activeChat: chat }),
  setMessages: (messages) => set({ messages }),
  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  appendStreamToken: (token) =>
    set((state) => ({ streamingContent: state.streamingContent + token })),
  setStreamingSources: (sources) => set({ streamingSources: sources }),
  setIsStreaming: (v) => set({ isStreaming: v }),
  clearStreaming: () =>
    set({ streamingContent: "", streamingSources: [], isStreaming: false }),
  setSelectedPaperIds: (ids) => set({ selectedPaperIds: ids }),
}));
