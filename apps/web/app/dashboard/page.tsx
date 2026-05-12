"use client";

import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import Link from "next/link";
import {
  BookOpen, MessageSquare, Upload, Search,
  TrendingUp, Clock, CheckCircle, FileText,
} from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { Skeleton } from "@/components/ui/Skeleton";
import { paperService } from "@/services/paperService";
import { chatService } from "@/services/chatService";
import { useAuthStore } from "@/store/authStore";
import { formatDistanceToNow } from "date-fns";

const quickActions = [
  { href: "/upload", icon: Upload, label: "Upload Paper", color: "bg-blue-500/10 text-blue-500" },
  { href: "/chat", icon: MessageSquare, label: "New Chat", color: "bg-purple-500/10 text-purple-500" },
  { href: "/search", icon: Search, label: "Search", color: "bg-green-500/10 text-green-500" },
  { href: "/library", icon: BookOpen, label: "Library", color: "bg-orange-500/10 text-orange-500" },
];

export default function DashboardPage() {
  const { user } = useAuthStore();

  const { data: papersData, isLoading: papersLoading } = useQuery({
    queryKey: ["papers"],
    queryFn: () => paperService.list(1, 5),
  });

  const { data: chatsData, isLoading: chatsLoading } = useQuery({
    queryKey: ["chats"],
    queryFn: () => chatService.listChats(1, 5),
  });

  const readyPapers = papersData?.papers.filter((p) => p.status === "ready").length ?? 0;
  const totalPapers = papersData?.total ?? 0;
  const totalChats = chatsData?.total ?? 0;

  return (
    <AppLayout>
      <div className="p-6 max-w-5xl mx-auto space-y-8">
        {/* Header */}
        <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
          <h1 className="text-2xl font-bold">
            Good morning, {user?.full_name?.split(" ")[0] ?? user?.username} 👋
          </h1>
          <p className="text-muted-foreground mt-1">
            Here&apos;s what&apos;s happening with your research
          </p>
        </motion.div>

        {/* Stats */}
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[
            { label: "Total Papers", value: totalPapers, icon: FileText, color: "text-blue-500" },
            { label: "Ready", value: readyPapers, icon: CheckCircle, color: "text-green-500" },
            { label: "Chats", value: totalChats, icon: MessageSquare, color: "text-purple-500" },
            { label: "This week", value: papersData?.papers.filter(p => {
              const d = new Date(p.created_at);
              const week = new Date(); week.setDate(week.getDate() - 7);
              return d > week;
            }).length ?? 0, icon: TrendingUp, color: "text-orange-500" },
          ].map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className="rounded-xl border border-border bg-card p-4"
            >
              <div className="flex items-center justify-between mb-2">
                <p className="text-xs text-muted-foreground">{stat.label}</p>
                <stat.icon className={`h-4 w-4 ${stat.color}`} />
              </div>
              {papersLoading ? (
                <Skeleton className="h-7 w-12" />
              ) : (
                <p className="text-2xl font-bold">{stat.value}</p>
              )}
            </motion.div>
          ))}
        </div>

        {/* Quick actions */}
        <div>
          <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">
            Quick Actions
          </h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {quickActions.map((action, i) => (
              <motion.div
                key={action.href}
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: i * 0.05 }}
              >
                <Link
                  href={action.href}
                  className="flex flex-col items-center gap-2 rounded-xl border border-border bg-card p-4 hover:border-primary/50 hover:shadow-sm transition-all text-center"
                >
                  <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${action.color}`}>
                    <action.icon className="h-5 w-5" />
                  </div>
                  <span className="text-sm font-medium">{action.label}</span>
                </Link>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Recent papers */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">
              Recent Papers
            </h2>
            <Link href="/library" className="text-xs text-primary hover:underline">
              View all
            </Link>
          </div>
          <div className="space-y-2">
            {papersLoading
              ? Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-16 rounded-xl" />
                ))
              : papersData?.papers.slice(0, 5).map((paper) => (
                  <Link
                    key={paper.id}
                    href={`/library`}
                    className="flex items-center gap-3 rounded-xl border border-border bg-card p-3 hover:border-primary/50 transition-all"
                  >
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                      <FileText className="h-4 w-4 text-primary" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{paper.title}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatDistanceToNow(new Date(paper.created_at), { addSuffix: true })}
                      </p>
                    </div>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${
                      paper.status === "ready"
                        ? "bg-green-500/20 text-green-600 dark:text-green-400"
                        : paper.status === "processing"
                        ? "bg-blue-500/20 text-blue-600 dark:text-blue-400"
                        : "bg-muted text-muted-foreground"
                    }`}>
                      {paper.status}
                    </span>
                  </Link>
                ))}
            {!papersLoading && totalPapers === 0 && (
              <div className="rounded-xl border border-dashed border-border p-8 text-center">
                <Upload className="h-8 w-8 text-muted-foreground mx-auto mb-2" />
                <p className="text-sm text-muted-foreground">No papers yet</p>
                <Link href="/upload" className="text-sm text-primary hover:underline mt-1 inline-block">
                  Upload your first paper
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* Recent chats */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">
              Recent Chats
            </h2>
            <Link href="/chat" className="text-xs text-primary hover:underline">
              View all
            </Link>
          </div>
          <div className="space-y-2">
            {chatsLoading
              ? Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-14 rounded-xl" />
                ))
              : chatsData?.chats.slice(0, 5).map((chat) => (
                  <Link
                    key={chat.id}
                    href={`/chat/${chat.id}`}
                    className="flex items-center gap-3 rounded-xl border border-border bg-card p-3 hover:border-primary/50 transition-all"
                  >
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-purple-500/10">
                      <MessageSquare className="h-4 w-4 text-purple-500" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{chat.title}</p>
                      <p className="text-xs text-muted-foreground">
                        {chat.message_count} messages ·{" "}
                        {formatDistanceToNow(new Date(chat.updated_at), { addSuffix: true })}
                      </p>
                    </div>
                  </Link>
                ))}
            {!chatsLoading && totalChats === 0 && (
              <div className="rounded-xl border border-dashed border-border p-8 text-center">
                <MessageSquare className="h-8 w-8 text-muted-foreground mx-auto mb-2" />
                <p className="text-sm text-muted-foreground">No chats yet</p>
                <Link href="/chat" className="text-sm text-primary hover:underline mt-1 inline-block">
                  Start a conversation
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
