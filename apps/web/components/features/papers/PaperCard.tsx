"use client";

import { motion } from "framer-motion";
import { FileText, Trash2, MessageSquare, BookOpen, Clock, CheckCircle, AlertCircle, Loader2 } from "lucide-react";
import { formatDistanceToNow } from "date-fns";
import { cn } from "@/utils/cn";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import type { Paper } from "@/types";

interface PaperCardProps {
  paper: Paper;
  onChat?: (paper: Paper) => void;
  onDelete?: (paper: Paper) => void;
  onView?: (paper: Paper) => void;
  selected?: boolean;
  onSelect?: (paper: Paper) => void;
}

const statusConfig = {
  pending: { icon: Clock, label: "Pending", variant: "warning" as const },
  processing: { icon: Loader2, label: "Processing", variant: "processing" as const },
  ready: { icon: CheckCircle, label: "Ready", variant: "success" as const },
  failed: { icon: AlertCircle, label: "Failed", variant: "destructive" as const },
};

export function PaperCard({
  paper, onChat, onDelete, onView, selected, onSelect,
}: PaperCardProps) {
  const status = statusConfig[paper.status];
  const StatusIcon = status.icon;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -2 }}
      className={cn(
        "group relative rounded-xl border bg-card p-4 transition-all cursor-pointer",
        "hover:border-primary/50 hover:shadow-md",
        selected && "border-primary bg-primary/5 ring-1 ring-primary"
      )}
      onClick={() => onSelect?.(paper)}
    >
      {/* Selection indicator */}
      {onSelect && (
        <div
          className={cn(
            "absolute top-3 right-3 h-4 w-4 rounded-full border-2 transition-all",
            selected
              ? "border-primary bg-primary"
              : "border-muted-foreground/30 group-hover:border-primary/50"
          )}
        >
          {selected && (
            <svg className="h-full w-full text-primary-foreground" viewBox="0 0 16 16" fill="currentColor">
              <path d="M13.78 4.22a.75.75 0 010 1.06l-7.25 7.25a.75.75 0 01-1.06 0L2.22 9.28a.75.75 0 011.06-1.06L6 10.94l6.72-6.72a.75.75 0 011.06 0z" />
            </svg>
          )}
        </div>
      )}

      <div className="flex items-start gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
          <FileText className="h-5 w-5 text-primary" />
        </div>

        <div className="flex-1 min-w-0">
          <h3 className="font-medium text-sm leading-tight line-clamp-2 pr-6">
            {paper.title}
          </h3>
          {paper.authors && (
            <p className="mt-0.5 text-xs text-muted-foreground truncate">{paper.authors}</p>
          )}

          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <Badge variant={status.variant} className="gap-1">
              <StatusIcon
                className={cn("h-3 w-3", paper.status === "processing" && "animate-spin")}
              />
              {status.label}
            </Badge>
            {paper.year && (
              <Badge variant="outline">{paper.year}</Badge>
            )}
            {paper.page_count > 0 && (
              <span className="text-xs text-muted-foreground">{paper.page_count} pages</span>
            )}
          </div>

          <p className="mt-1.5 text-xs text-muted-foreground">
            {formatDistanceToNow(new Date(paper.created_at), { addSuffix: true })}
          </p>
        </div>
      </div>

      {/* Actions */}
      <div className="mt-3 flex items-center gap-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
        {paper.status === "ready" && onChat && (
          <Button
            size="sm"
            variant="outline"
            className="h-7 text-xs gap-1"
            onClick={(e) => { e.stopPropagation(); onChat(paper); }}
          >
            <MessageSquare className="h-3 w-3" />
            Chat
          </Button>
        )}
        {onView && (
          <Button
            size="sm"
            variant="ghost"
            className="h-7 text-xs gap-1"
            onClick={(e) => { e.stopPropagation(); onView(paper); }}
          >
            <BookOpen className="h-3 w-3" />
            View
          </Button>
        )}
        {onDelete && (
          <Button
            size="sm"
            variant="ghost"
            className="h-7 text-xs gap-1 text-destructive hover:text-destructive ml-auto"
            onClick={(e) => { e.stopPropagation(); onDelete(paper); }}
          >
            <Trash2 className="h-3 w-3" />
          </Button>
        )}
      </div>
    </motion.div>
  );
}
