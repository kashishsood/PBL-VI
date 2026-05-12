"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { FileText, ChevronDown, ChevronUp } from "lucide-react";
import { cn } from "@/utils/cn";
import type { SourceChunk } from "@/types";

interface SourceCardProps {
  source: SourceChunk;
  index: number;
}

export function SourceCard({ source, index }: SourceCardProps) {
  const [expanded, setExpanded] = useState(false);
  const score = Math.round(source.similarity_score * 100);

  return (
    <motion.div
      initial={{ opacity: 0, x: -4 }}
      animate={{ opacity: 1, x: 0 }}
      className="rounded-lg border border-border bg-background/50 overflow-hidden"
    >
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center gap-2 px-3 py-2 text-left hover:bg-accent/50 transition-colors"
      >
        <div className="flex h-5 w-5 shrink-0 items-center justify-center rounded bg-primary/10 text-primary text-xs font-bold">
          {index}
        </div>
        <FileText className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
        <div className="flex-1 min-w-0">
          <p className="text-xs font-medium truncate">{source.paper_title}</p>
          <p className="text-xs text-muted-foreground">
            {source.page_number ? `Page ${source.page_number}` : ""}
            {source.section_title ? ` · ${source.section_title}` : ""}
          </p>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          <div
            className={cn(
              "text-xs px-1.5 py-0.5 rounded-full font-medium",
              score >= 80
                ? "bg-green-500/20 text-green-600 dark:text-green-400"
                : score >= 60
                ? "bg-yellow-500/20 text-yellow-600 dark:text-yellow-400"
                : "bg-muted text-muted-foreground"
            )}
          >
            {score}%
          </div>
          {expanded ? (
            <ChevronUp className="h-3.5 w-3.5 text-muted-foreground" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
          )}
        </div>
      </button>

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.15 }}
            className="overflow-hidden"
          >
            <div className="border-t border-border px-3 py-2">
              <p className="text-xs text-muted-foreground leading-relaxed line-clamp-6">
                {source.content}
              </p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
