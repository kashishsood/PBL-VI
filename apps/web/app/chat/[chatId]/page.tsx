"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowLeft, BookOpen } from "lucide-react";
import toast from "react-hot-toast";
import { AppLayout } from "@/components/layout/AppLayout";
import { MessageBubble, StreamingBubble } from "@/components/features/chat/MessageBubble";
import { ChatInput } from "@/components/features/chat/ChatInput";
import { SourceCard } from "@/components/features/chat/SourceCard";
import { Skeleton } from "@/components/ui/Skeleton";
import { Button } from "@/components/ui/Button";
import { chatService } from "@/services/chatService";
import { useChatStore } from "@/store/chatStore";
import type { Message, SourceChunk } from "@/types";

export default function ChatPage() {
  const { chatId } = useParams<{ chatId: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<boolean>(false);

  const {
    messages, setMessages, addMessage,
    isStreaming, setIsStreaming,
    streamingContent, appendStreamToken, clearStreaming,
    streamingSources, setStreamingSources,
  } = useChatStore();

  const { data: chatHistory, isLoading } = useQuery({
    queryKey: ["chat", chatId],
    queryFn: () => chatService.getChat(chatId),
    enabled: !!chatId,
  });

  useEffect(() => {
    if (chatHistory) {
      setMessages(chatHistory.messages);
    }
  }, [chatHistory, setMessages]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  const handleSend = async (content: string) => {
    if (isStreaming) return;

    // Optimistically add user message
    const userMsg: Message = {
      id: `temp-${Date.now()}`,
      chat_id: chatId,
      role: "user",
      content,
      sources: null,
      confidence: null,
      used_rag: false,
      created_at: new Date().toISOString(),
    };
    addMessage(userMsg);
    setIsStreaming(true);
    abortRef.current = false;

    try {
      await chatService.streamMessage(chatId, content, {
        onToken: (token) => {
          if (!abortRef.current) appendStreamToken(token);
        },
        onSources: (sources) => {
          setStreamingSources(sources);
        },
        onDone: (messageId) => {
          // Replace streaming content with persisted message
          const assistantMsg: Message = {
            id: messageId,
            chat_id: chatId,
            role: "assistant",
            content: useChatStore.getState().streamingContent,
            sources: useChatStore.getState().streamingSources,
            confidence: null,
            used_rag: true,
            created_at: new Date().toISOString(),
          };
          addMessage(assistantMsg);
          clearStreaming();
          queryClient.invalidateQueries({ queryKey: ["chats"] });
        },
        onError: (error) => {
          toast.error(`Error: ${error}`);
          clearStreaming();
        },
      });
    } catch (err) {
      toast.error("Failed to send message");
      clearStreaming();
    }
  };

  const handleStop = () => {
    abortRef.current = true;
    clearStreaming();
  };

  if (isLoading) {
    return (
      <AppLayout>
        <div className="flex h-full flex-col">
          <div className="flex-1 p-4 space-y-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className={`h-16 rounded-2xl ${i % 2 === 0 ? "ml-auto w-2/3" : "w-3/4"}`} />
            ))}
          </div>
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <div className="flex h-full flex-col">
        {/* Header */}
        <div className="flex items-center gap-3 border-b border-border px-4 py-3">
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            onClick={() => router.push("/chat")}
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div className="flex-1 min-w-0">
            <h1 className="font-semibold text-sm truncate">
              {chatHistory?.chat.title ?? "Chat"}
            </h1>
            <p className="text-xs text-muted-foreground">
              {chatHistory?.chat.paper_ids?.length ?? 0} paper
              {(chatHistory?.chat.paper_ids?.length ?? 0) !== 1 ? "s" : ""}
            </p>
          </div>
          <div className="flex items-center gap-1">
            <BookOpen className="h-4 w-4 text-muted-foreground" />
            <span className="text-xs text-muted-foreground">
              {chatHistory?.chat.paper_ids?.length ?? 0}
            </span>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto">
          {messages.length === 0 && !isStreaming && (
            <div className="flex h-full items-center justify-center">
              <div className="text-center text-muted-foreground">
                <BookOpen className="h-10 w-10 mx-auto mb-3 opacity-30" />
                <p className="font-medium">Ask anything about your papers</p>
                <p className="text-sm mt-1">
                  I&apos;ll search through the content and cite my sources
                </p>
              </div>
            </div>
          )}

          <div className="py-4">
            <AnimatePresence initial={false}>
              {messages.map((msg) => (
                <MessageBubble key={msg.id} message={msg} />
              ))}
            </AnimatePresence>

            {/* Streaming response */}
            {isStreaming && (
              <>
                {streamingSources.length > 0 && (
                  <div className="px-4 py-2">
                    <p className="text-xs text-muted-foreground mb-1.5">Searching sources...</p>
                    <div className="flex flex-col gap-1.5 max-w-[80%]">
                      {streamingSources.map((s, i) => (
                        <SourceCard key={i} source={s} index={i + 1} />
                      ))}
                    </div>
                  </div>
                )}
                <StreamingBubble content={streamingContent} />
              </>
            )}
          </div>
          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <ChatInput
          onSend={handleSend}
          onStop={handleStop}
          isStreaming={isStreaming}
        />
      </div>
    </AppLayout>
  );
}
