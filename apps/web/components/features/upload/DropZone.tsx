"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { motion, AnimatePresence } from "framer-motion";
import { Upload, FileText, X, CheckCircle, AlertCircle, Loader2 } from "lucide-react";
import { cn } from "@/utils/cn";
import { Button } from "@/components/ui/Button";
import type { UploadingFile } from "@/types";

interface DropZoneProps {
  onUpload: (files: File[]) => void;
  uploadingFiles: UploadingFile[];
  onRemove: (id: string) => void;
}

export function DropZone({ onUpload, uploadingFiles, onRemove }: DropZoneProps) {
  const onDrop = useCallback(
    (accepted: File[]) => {
      const pdfs = accepted.filter((f) => f.type === "application/pdf");
      if (pdfs.length) onUpload(pdfs);
    },
    [onUpload]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
    multiple: true,
  });

  return (
    <div className="space-y-4">
      {/* Drop area */}
      <div
        {...getRootProps()}
        className={cn(
          "relative flex flex-col items-center justify-center rounded-2xl border-2 border-dashed",
          "p-12 text-center transition-all cursor-pointer",
          isDragActive
            ? "border-primary bg-primary/5 scale-[1.01]"
            : "border-border hover:border-primary/50 hover:bg-accent/30"
        )}
      >
        <input {...getInputProps()} />
        <motion.div
          animate={{ scale: isDragActive ? 1.1 : 1 }}
          className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10 mb-4"
        >
          <Upload className={cn("h-8 w-8 text-primary", isDragActive && "animate-bounce")} />
        </motion.div>
        <h3 className="text-lg font-semibold">
          {isDragActive ? "Drop your PDFs here" : "Upload Research Papers"}
        </h3>
        <p className="mt-1 text-sm text-muted-foreground">
          Drag & drop PDF files, or click to browse
        </p>
        <p className="mt-1 text-xs text-muted-foreground">
          Maximum file size: 50MB per file
        </p>
        <Button className="mt-4" variant="outline" size="sm">
          Browse Files
        </Button>
      </div>

      {/* Upload queue */}
      <AnimatePresence>
        {uploadingFiles.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="space-y-2"
          >
            {uploadingFiles.map((uf) => (
              <motion.div
                key={uf.id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 10 }}
                className="flex items-center gap-3 rounded-lg border border-border bg-card p-3"
              >
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                  <FileText className="h-4 w-4 text-primary" />
                </div>

                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{uf.file.name}</p>
                  <div className="mt-1 flex items-center gap-2">
                    {uf.status === "uploading" && (
                      <>
                        <div className="flex-1 h-1.5 rounded-full bg-muted overflow-hidden">
                          <motion.div
                            className="h-full bg-primary rounded-full"
                            initial={{ width: 0 }}
                            animate={{ width: `${uf.progress}%` }}
                          />
                        </div>
                        <span className="text-xs text-muted-foreground shrink-0">
                          {uf.progress}%
                        </span>
                      </>
                    )}
                    {uf.status === "processing" && (
                      <span className="text-xs text-blue-500 flex items-center gap-1">
                        <Loader2 className="h-3 w-3 animate-spin" />
                        Processing...
                      </span>
                    )}
                    {uf.status === "done" && (
                      <span className="text-xs text-green-500 flex items-center gap-1">
                        <CheckCircle className="h-3 w-3" />
                        Ready
                      </span>
                    )}
                    {uf.status === "error" && (
                      <span className="text-xs text-destructive flex items-center gap-1">
                        <AlertCircle className="h-3 w-3" />
                        {uf.error || "Upload failed"}
                      </span>
                    )}
                  </div>
                </div>

                <button
                  onClick={() => onRemove(uf.id)}
                  className="shrink-0 text-muted-foreground hover:text-foreground transition-colors"
                >
                  <X className="h-4 w-4" />
                </button>
              </motion.div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
