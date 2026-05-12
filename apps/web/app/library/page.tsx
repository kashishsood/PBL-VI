"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { Search, Filter, BookOpen } from "lucide-react";
import toast from "react-hot-toast";
import { AppLayout } from "@/components/layout/AppLayout";
import { PaperCard } from "@/components/features/papers/PaperCard";
import { Input } from "@/components/ui/Input";
import { Skeleton } from "@/components/ui/Skeleton";
import { paperService } from "@/services/paperService";
import { chatService } from "@/services/chatService";
import type { Paper } from "@/types";

export default function LibraryPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const { data, isLoading } = useQuery({
    queryKey: ["papers"],
    queryFn: () => paperService.list(1, 100),
  });

  const deleteMutation = useMutation({
    mutationFn: (paperId: string) => paperService.delete(paperId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["papers"] });
      toast.success("Paper deleted");
    },
    onError: () => toast.error("Failed to delete paper"),
  });

  const createChatMutation = useMutation({
    mutationFn: (paper: Paper) =>
      chatService.createChat({ paper_ids: [paper.id], mode: "single" }),
    onSuccess: (chat) => router.push(`/chat/${chat.id}`),
    onError: () => toast.error("Failed to create chat"),
  });

  const filtered = data?.papers.filter((p) => {
    const matchesSearch =
      !search ||
      p.title.toLowerCase().includes(search.toLowerCase()) ||
      p.authors?.toLowerCase().includes(search.toLowerCase());
    const matchesStatus = statusFilter === "all" || p.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <AppLayout>
      <div className="p-6 space-y-6">
        <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
          <h1 className="text-2xl font-bold">Paper Library</h1>
          <p className="text-muted-foreground mt-1">
            {data?.total ?? 0} papers in your library
          </p>
        </motion.div>

        {/* Filters */}
        <div className="flex items-center gap-3">
          <div className="flex-1 max-w-sm">
            <Input
              placeholder="Search papers..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              leftIcon={<Search className="h-4 w-4" />}
            />
          </div>
          <div className="flex items-center gap-1 rounded-lg border border-border p-1">
            {["all", "ready", "processing", "pending"].map((s) => (
              <button
                key={s}
                onClick={() => setStatusFilter(s)}
                className={`px-3 py-1 rounded-md text-xs font-medium transition-colors capitalize ${
                  statusFilter === s
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        {/* Grid */}
        {isLoading ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-40 rounded-xl" />
            ))}
          </div>
        ) : filtered?.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-20 text-muted-foreground">
            <BookOpen className="h-12 w-12 mb-3 opacity-30" />
            <p className="text-lg font-medium">No papers found</p>
            <p className="text-sm">Try adjusting your search or upload new papers</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {filtered?.map((paper, i) => (
              <motion.div
                key={paper.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.03 }}
              >
                <PaperCard
                  paper={paper}
                  onChat={(p) => createChatMutation.mutate(p)}
                  onDelete={(p) => {
                    if (confirm(`Delete "${p.title}"?`)) {
                      deleteMutation.mutate(p.id);
                    }
                  }}
                />
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
