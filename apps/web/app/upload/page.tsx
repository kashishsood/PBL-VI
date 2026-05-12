"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { useQueryClient } from "@tanstack/react-query";
import toast from "react-hot-toast";
import { AppLayout } from "@/components/layout/AppLayout";
import { DropZone } from "@/components/features/upload/DropZone";
import { Button } from "@/components/ui/Button";
import { paperService } from "@/services/paperService";
import type { UploadingFile } from "@/types";
import { MessageSquare } from "lucide-react";

export default function UploadPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [uploadingFiles, setUploadingFiles] = useState<UploadingFile[]>([]);

  const handleUpload = useCallback(async (files: File[]) => {
    const newEntries: UploadingFile[] = files.map((f) => ({
      id: `${f.name}-${Date.now()}`,
      file: f,
      progress: 0,
      status: "uploading",
    }));
    setUploadingFiles((prev) => [...prev, ...newEntries]);

    for (const entry of newEntries) {
      try {
        // Simulate upload progress
        for (let p = 10; p <= 90; p += 20) {
          await new Promise((r) => setTimeout(r, 150));
          setUploadingFiles((prev) =>
            prev.map((f) => (f.id === entry.id ? { ...f, progress: p } : f))
          );
        }

        const result = await paperService.upload(entry.file);

        setUploadingFiles((prev) =>
          prev.map((f) =>
            f.id === entry.id
              ? { ...f, progress: 100, status: "processing", paperId: result.paper_id }
              : f
          )
        );

        // Poll for completion
        const pollInterval = setInterval(async () => {
          try {
            const status = await paperService.getStatus(result.paper_id);
            if (status.status === "ready") {
              clearInterval(pollInterval);
              setUploadingFiles((prev) =>
                prev.map((f) =>
                  f.id === entry.id ? { ...f, status: "done" } : f
                )
              );
              queryClient.invalidateQueries({ queryKey: ["papers"] });
              toast.success(`"${entry.file.name}" is ready!`);
            } else if (status.status === "failed") {
              clearInterval(pollInterval);
              setUploadingFiles((prev) =>
                prev.map((f) =>
                  f.id === entry.id ? { ...f, status: "error", error: "Processing failed" } : f
                )
              );
            }
          } catch {
            clearInterval(pollInterval);
          }
        }, 3000);

      } catch (err: any) {
        setUploadingFiles((prev) =>
          prev.map((f) =>
            f.id === entry.id
              ? { ...f, status: "error", error: err?.response?.data?.detail || "Upload failed" }
              : f
          )
        );
        toast.error(`Failed to upload "${entry.file.name}"`);
      }
    }
  }, [queryClient]);

  const handleRemove = (id: string) => {
    setUploadingFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const doneFiles = uploadingFiles.filter((f) => f.status === "done");

  return (
    <AppLayout>
      <div className="p-6 max-w-2xl mx-auto space-y-6">
        <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
          <h1 className="text-2xl font-bold">Upload Papers</h1>
          <p className="text-muted-foreground mt-1">
            Upload PDF research papers to start chatting with them
          </p>
        </motion.div>

        <DropZone
          onUpload={handleUpload}
          uploadingFiles={uploadingFiles}
          onRemove={handleRemove}
        />

        {doneFiles.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex items-center justify-between rounded-xl border border-green-500/30 bg-green-500/10 p-4"
          >
            <p className="text-sm font-medium text-green-600 dark:text-green-400">
              {doneFiles.length} paper{doneFiles.length > 1 ? "s" : ""} ready to chat!
            </p>
            <Button
              size="sm"
              onClick={() => router.push("/chat")}
              className="gap-1.5"
            >
              <MessageSquare className="h-3.5 w-3.5" />
              Start chatting
            </Button>
          </motion.div>
        )}
      </div>
    </AppLayout>
  );
}
