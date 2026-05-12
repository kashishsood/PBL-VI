"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Plus, MessageSquare, Trash2, BookOpen } from "lucide-react";
import toast from "react-hot-toast";
import { AppLayout } from "@/components/layout/AppLayout";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import { PaperCard } from "@/components/features/papers/PaperCard";
import { chatService } from "@/services/chatService";
import { paperService } from "@/services/paperService";
import { formatDistanceToNow } from "date-fns";
import type { Paper } from "@/types";

export default function ChatListPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [selectedPapers, setSelectedPapers] = useState<string[]>([]);
  const [showPaperPicker, setShowPaperPicker] = useState(false);

  const { data: chatsData, isLoading: chatsLoading } = useQuery({
    queryKey: ["chats"],
    queryFn: () => chatService.listChats(),
  });

  const { data: papersData } = useQuery({
    queryKey: ["papers", "ready"],
    queryFn: () => paperService.list(1, 100, "ready"),
    enabled: showPaperPicker,
  });

  const createChatMutation = useMutation({
    mutationFn: () =>
      chatService.createChat({
        paper_ids: selectedPapers,
        mode: selectedPapers.length > 1 ? "multi" : "single",
      }),
    onSuccess: (chat) => {
      queryClient.invalidateQueries({ queryKey: ["chats"] });
      router.push(`/chat/${chat.id}`);
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.detail || "Failed to create chat");
    },
  });

  const deleteChatMutation = useMutation({
    mutationFn: (chatId: string) => chatService.deleteChat(chatId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["chats"] });
      toast.success("Chat deleted");
    },
  });

  const togglePaper = (paper: Paper) => {
    setSelectedPapers((prev) =>
      prev.includes(paper.id) ? prev.filter((id) => id !== paper.id) : [...prev, paper.id]
    );
  };

  return (
    <AppLayout>
      <div className="flex h-full">
        {/* Chat list */}
        <div className="w-72 border-r border-border flex flex-col">
          <div className="p-4 border-b border-border">
            <Button
              className="w-full gap-2"
              onClick={() => setShowPaperPicker(true)}
            >
              <Plus className="h-4 w-4" />
              New Chat
            </Button>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {chatsLoading
              ? Array.from({ length: 5 }).map((_, i) => (
                  <Skeleton key={i} className="h-14 rounded-lg" />
                ))
              : chatsData?.chats.map((chat) => (
                  <div
                    key={chat.id}
                    className="group flex items-center gap-2 rounded-lg p-2 hover:bg-accent cursor-pointer transition-colors"
                    onClick={() => router.push(`/chat/${chat.id}`)}
                  >
                    <MessageSquare className="h-4 w-4 shrink-0 text-muted-foreground" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{chat.title}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatDistanceToNow(new Date(chat.updated_at), { addSuffix: true })}
                      </p>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteChatMutation.mutate(chat.id);
                      }}
                      className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive transition-all"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
          </div>
        </div>

        {/* Main area */}
        <div className="flex-1 flex items-center justify-center">
          {showPaperPicker ? (
            <div className="w-full max-w-2xl p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-semibold">Select Papers</h2>
                  <p className="text-sm text-muted-foreground">
                    Choose one or more papers to chat with
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => { setShowPaperPicker(false); setSelectedPapers([]); }}
                >
                  Cancel
                </Button>
              </div>

              <div className="grid grid-cols-1 gap-3 max-h-[60vh] overflow-y-auto">
                {papersData?.papers.map((paper) => (
                  <PaperCard
                    key={paper.id}
                    paper={paper}
                    selected={selectedPapers.includes(paper.id)}
                    onSelect={togglePaper}
                  />
                ))}
                {papersData?.papers.length === 0 && (
                  <div className="text-center py-12 text-muted-foreground">
                    <BookOpen className="h-8 w-8 mx-auto mb-2" />
                    <p>No ready papers. Upload some first.</p>
                  </div>
                )}
              </div>

              {selectedPapers.length > 0 && (
                <Button
                  className="w-full"
                  onClick={() => createChatMutation.mutate()}
                  isLoading={createChatMutation.isPending}
                >
                  Start chat with {selectedPapers.length} paper{selectedPapers.length > 1 ? "s" : ""}
                </Button>
              )}
            </div>
          ) : (
            <div className="text-center text-muted-foreground">
              <MessageSquare className="h-12 w-12 mx-auto mb-3 opacity-30" />
              <p className="text-lg font-medium">Select a chat or start a new one</p>
              <p className="text-sm mt-1">Choose papers and ask anything</p>
            </div>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
