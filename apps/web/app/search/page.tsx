"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Search, FileText, Loader2 } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { chatService } from "@/services/chatService";
import type { SearchResult } from "@/types";
import { cn } from "@/utils/cn";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [searched, setSearched] = useState(false);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setIsSearching(true);
    setSearched(true);
    try {
      const res = await chatService.semanticSearch({ query, top_k: 15 });
      setResults(res.results);
    } catch {
      setResults([]);
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <AppLayout>
      <div className="p-6 max-w-3xl mx-auto space-y-6">
        <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
          <h1 className="text-2xl font-bold">Semantic Search</h1>
          <p className="text-muted-foreground mt-1">
            Search across all your papers using natural language
          </p>
        </motion.div>

        {/* Search bar */}
        <div className="flex gap-2">
          <div className="flex-1">
            <Input
              placeholder="e.g. transformer attention mechanism for NLP tasks"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              leftIcon={<Search className="h-4 w-4" />}
            />
          </div>
          <Button onClick={handleSearch} isLoading={isSearching} className="shrink-0">
            Search
          </Button>
        </div>

        {/* Results */}
        <AnimatePresence>
          {isSearching && (
            <div className="flex items-center gap-2 text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span className="text-sm">Searching across your papers...</span>
            </div>
          )}

          {!isSearching && searched && results.length === 0 && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-center py-12 text-muted-foreground"
            >
              <Search className="h-8 w-8 mx-auto mb-2 opacity-30" />
              <p>No results found for &quot;{query}&quot;</p>
            </motion.div>
          )}

          {!isSearching && results.length > 0 && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="space-y-3"
            >
              <p className="text-sm text-muted-foreground">
                {results.length} results for &quot;{query}&quot;
              </p>
              {results.map((result, i) => (
                <motion.div
                  key={result.chunk_id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.04 }}
                  className="rounded-xl border border-border bg-card p-4 hover:border-primary/50 transition-all"
                >
                  <div className="flex items-start gap-3">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                      <FileText className="h-4 w-4 text-primary" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <p className="text-sm font-medium truncate">{result.paper_title}</p>
                        <span
                          className={cn(
                            "text-xs px-2 py-0.5 rounded-full shrink-0 font-medium",
                            result.similarity_score >= 0.8
                              ? "bg-green-500/20 text-green-600 dark:text-green-400"
                              : result.similarity_score >= 0.6
                              ? "bg-yellow-500/20 text-yellow-600 dark:text-yellow-400"
                              : "bg-muted text-muted-foreground"
                          )}
                        >
                          {Math.round(result.similarity_score * 100)}% match
                        </span>
                      </div>
                      <p className="text-xs text-muted-foreground mb-2">
                        {result.page_number ? `Page ${result.page_number}` : ""}
                        {result.section_title ? ` · ${result.section_title}` : ""}
                      </p>
                      <p className="text-sm text-muted-foreground leading-relaxed line-clamp-4">
                        {result.content}
                      </p>
                    </div>
                  </div>
                </motion.div>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </AppLayout>
  );
}
