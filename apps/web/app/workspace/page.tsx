"use client";

import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { FlaskConical, BookOpen, GitCompare, HelpCircle, Loader2 } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import toast from "react-hot-toast";
import { AppLayout } from "@/components/layout/AppLayout";
import { Button } from "@/components/ui/Button";
import { PaperCard } from "@/components/features/papers/PaperCard";
import { paperService } from "@/services/paperService";
import { chatService } from "@/services/chatService";
import type { Paper } from "@/types";

type WorkspaceMode = "review" | "compare" | "questions";

export default function WorkspacePage() {
  const [mode, setMode] = useState<WorkspaceMode>("review");
  const [selectedPapers, setSelectedPapers] = useState<string[]>([]);
  const [result, setResult] = useState<string>("");
  const [focusTopic, setFocusTopic] = useState("");

  const { data: papersData } = useQuery({
    queryKey: ["papers", "ready"],
    queryFn: () => paperService.list(1, 100, "ready"),
  });

  const reviewMutation = useMutation({
    mutationFn: () =>
      chatService.generateLiteratureReview({
        paper_ids: selectedPapers,
        focus_topic: focusTopic || undefined,
      }),
    onSuccess: (data) => setResult(data.literature_review),
    onError: () => toast.error("Failed to generate review"),
  });

  const compareMutation = useMutation({
    mutationFn: () => chatService.comparePapers({ paper_ids: selectedPapers }),
    onSuccess: (data) => setResult(data.comparison),
    onError: () => toast.error("Failed to compare papers"),
  });

  const questionsMutation = useMutation({
    mutationFn: () =>
      chatService.generateResearchQuestions({ paper_id: selectedPapers[0], count: 5 }),
    onSuccess: (data) => setResult(data.questions),
    onError: () => toast.error("Failed to generate questions"),
  });

  const isLoading =
    reviewMutation.isPending || compareMutation.isPending || questionsMutation.isPending;

  const togglePaper = (paper: Paper) => {
    setSelectedPapers((prev) =>
      prev.includes(paper.id) ? prev.filter((id) => id !== paper.id) : [...prev, paper.id]
    );
  };

  const handleRun = () => {
    if (mode === "review") reviewMutation.mutate();
    else if (mode === "compare") compareMutation.mutate();
    else questionsMutation.mutate();
  };

  const modes = [
    { id: "review" as const, icon: BookOpen, label: "Literature Review", min: 2 },
    { id: "compare" as const, icon: GitCompare, label: "Compare Papers", min: 2 },
    { id: "questions" as const, icon: HelpCircle, label: "Research Questions", min: 1 },
  ];

  const currentMode = modes.find((m) => m.id === mode)!;
  const canRun = selectedPapers.length >= currentMode.min;

  return (
    <AppLayout>
      <div className="flex h-full">
        {/* Left panel */}
        <div className="w-80 border-r border-border flex flex-col">
          <div className="p-4 border-b border-border">
            <h2 className="font-semibold flex items-center gap-2">
              <FlaskConical className="h-4 w-4 text-primary" />
              Research Workspace
            </h2>
          </div>

          {/* Mode selector */}
          <div className="p-3 border-b border-border space-y-1">
            {modes.map((m) => (
              <button
                key={m.id}
                onClick={() => { setMode(m.id); setResult(""); setSelectedPapers([]); }}
                className={`flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm transition-colors ${
                  mode === m.id
                    ? "bg-primary/10 text-primary font-medium"
                    : "text-muted-foreground hover:bg-accent"
                }`}
              >
                <m.icon className="h-4 w-4" />
                {m.label}
              </button>
            ))}
          </div>

          {/* Paper selection */}
          <div className="flex-1 overflow-y-auto p-3 space-y-2">
            <p className="text-xs text-muted-foreground font-medium uppercase tracking-wider">
              Select Papers (min {currentMode.min})
            </p>
            {papersData?.papers.map((paper) => (
              <PaperCard
                key={paper.id}
                paper={paper}
                selected={selectedPapers.includes(paper.id)}
                onSelect={togglePaper}
              />
            ))}
          </div>

          {/* Focus topic (for review) */}
          {mode === "review" && (
            <div className="p-3 border-t border-border">
              <input
                className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
                placeholder="Focus topic (optional)"
                value={focusTopic}
                onChange={(e) => setFocusTopic(e.target.value)}
              />
            </div>
          )}

          <div className="p-3 border-t border-border">
            <Button
              className="w-full"
              onClick={handleRun}
              disabled={!canRun || isLoading}
              isLoading={isLoading}
            >
              {isLoading ? "Generating..." : `Generate ${currentMode.label}`}
            </Button>
          </div>
        </div>

        {/* Result panel */}
        <div className="flex-1 overflow-y-auto p-6">
          {isLoading && (
            <div className="flex items-center gap-3 text-muted-foreground">
              <Loader2 className="h-5 w-5 animate-spin" />
              <span>Generating with AI...</span>
            </div>
          )}

          {!isLoading && result && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="prose-research max-w-none"
            >
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{result}</ReactMarkdown>
            </motion.div>
          )}

          {!isLoading && !result && (
            <div className="flex h-full items-center justify-center text-muted-foreground">
              <div className="text-center">
                <FlaskConical className="h-12 w-12 mx-auto mb-3 opacity-30" />
                <p className="text-lg font-medium">Research Workspace</p>
                <p className="text-sm mt-1">
                  Select papers and choose a research task to get started
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
