/**
 * Buddy Page
 *
 * Purpose: "Ask anything."
 *
 * Data sources:
 * - POST /api/chat/message
 * - GET /api/chat/history
 * - GET /api/chat/suggestions
 */

import { useEffect, useRef, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Send, Loader2, RefreshCw } from "lucide-react";
import { api } from "@/services/api";
import Loading from "@/components/shared/Loading";
import type { ChatMessage, ChatSuggestion } from "@/types";

// ============================================================================
// PAGE
// ============================================================================

export default function BuddyPage() {
  const queryClient = useQueryClient();
  const [input, setInput] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Fetch chat history
  const { data: history, isLoading: historyLoading, error: historyError, refetch: refetchHistory } = useQuery<ChatMessage[]>({
    queryKey: ["chat", "history"],
    queryFn: () => api.get("/api/chat/history"),
  });

  // Fetch suggestions
  const { data: suggestions } = useQuery<ChatSuggestion[]>({
    queryKey: ["chat", "suggestions"],
    queryFn: () => api.get("/api/chat/suggestions"),
  });

  // Send message mutation
  const sendMutation = useMutation<ChatMessage, Error, string>({
    mutationFn: (content: string) =>
      api.post("/api/chat/message", { content }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["chat", "history"] });
      queryClient.invalidateQueries({ queryKey: ["chat", "suggestions"] });
    },
  });

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [history, sendMutation.isPending]);

  function handleSend(message?: string) {
    const content = message || input.trim();
    if (!content || sendMutation.isPending) return;
    setInput("");
    sendMutation.mutate(content);
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  const messages = history || [];

  if (historyLoading) {
    return (
      <div className="flex h-[calc(100dvh-150px)] min-h-[420px] flex-col sm:h-[calc(100dvh-180px)]">
        <div className="mb-3 space-y-0.5">
          <p className="section-kicker">Assistant</p>
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Buddy</h1>
          <p className="text-text-secondary text-sm">Ask me about your day</p>
        </div>
        <Loading />
      </div>
    );
  }

  if (historyError) {
    return (
      <div className="flex h-[calc(100dvh-150px)] min-h-[420px] flex-col sm:h-[calc(100dvh-180px)]">
        <div className="mb-3 space-y-0.5">
          <p className="section-kicker">Assistant</p>
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Buddy</h1>
          <p className="text-text-secondary text-sm">Ask me about your day</p>
        </div>
        <div className="rounded-card border border-red-100 bg-red-50/90 p-4 text-center space-y-2">
          <p className="text-sm text-red-700">Couldn't load chat history</p>
          <button
            onClick={() => refetchHistory()}
            className="inline-flex items-center gap-1 text-xs text-primary font-medium"
          >
            <RefreshCw className="w-3 h-3" /> Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100dvh-150px)] min-h-[420px] flex-col sm:h-[calc(100dvh-180px)]">
      {/* Header */}
      <div className="mb-3 space-y-0.5">
        <p className="section-kicker">Assistant</p>
        <h1 className="text-2xl font-bold tracking-tight text-text-primary">Buddy</h1>
        <p className="text-text-secondary text-sm">Ask me about your day</p>
      </div>

      {/* Messages Area */}
      <div className="no-scrollbar mb-3 flex-1 space-y-3 overflow-y-auto rounded-card border border-[#DDE4E0] bg-white p-3 shadow-none">
        {messages.length === 0 && !sendMutation.isPending && (
          <div className="max-w-[88%] rounded-card border border-primary/20 bg-primary-light p-4">
            <p className="text-sm text-text-primary">
              Hey! I'm your PocketBuddy. Ask me about your schedule, budget, wellness, or goals. I'll use what I know about you to help.
            </p>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[92%] rounded-2xl px-4 py-3 shadow-none sm:max-w-[78%] ${
                msg.role === "user"
                  ? "bg-primary text-white"
                  : "border border-[#DDE4E0] bg-white text-text-primary"
              }`}
            >
              <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
            </div>
          </div>
        ))}

        {/* Typing indicator */}
        {sendMutation.isPending && (
          <div className="flex justify-start">
            <div className="flex items-center gap-2 rounded-2xl border border-[#DDE4E0] bg-white px-4 py-3 shadow-none">
              <Loader2 className="w-4 h-4 text-primary animate-spin" />
              <span className="text-sm text-text-secondary">Thinking...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Suggestions */}
      {suggestions && suggestions.length > 0 && messages.length < 4 && (
        <div className="no-scrollbar mb-2 flex gap-2 overflow-x-auto pb-2">
          {suggestions.map((s, i) => (
            <button
              key={i}
              onClick={() => handleSend(s.text)}
              disabled={sendMutation.isPending}
              className="max-w-[80vw] whitespace-nowrap px-3 py-2 rounded-full text-xs font-medium
                         bg-white border border-gray-200 text-text-secondary
                         hover:border-primary hover:text-primary transition-colors
                         disabled:opacity-50"
            >
              {s.text}
            </button>
          ))}
        </div>
      )}

      {/* Input Area */}
      <div className="app-card flex items-center gap-2 p-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask PocketBuddy..."
          disabled={sendMutation.isPending}
          className="flex-1 rounded-full border border-gray-200 bg-white px-4 py-3
                     text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/10
                     disabled:opacity-60"
        />
        <button
          onClick={() => handleSend()}
          disabled={!input.trim() || sendMutation.isPending}
          className="rounded-full bg-primary px-4 py-3 text-white
                     disabled:opacity-60 disabled:cursor-not-allowed
                     hover:bg-primary/90 transition-colors"
          aria-label="Send message"
        >
          <Send className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
