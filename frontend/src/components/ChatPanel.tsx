import React, { useEffect, useRef } from "react";
import ReactMarkdown from "react-markdown";

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

interface ChatPanelProps {
  messages: ChatMessage[];
  input: string;
  onInputChange: (value: string) => void;
  onSend: () => void;
  sending: boolean;
  suggestions: string[];
  onSuggestionClick: (text: string) => void;
  topK: number;
  onTopKChange: (value: number) => void;
  includeNearby: boolean;
  onIncludeNearbyChange: (value: boolean) => void;
  showCitations: boolean;
  onShowCitationsChange: (value: boolean) => void;
}

export default function ChatPanel({
  messages,
  input,
  onInputChange,
  onSend,
  sending,
  suggestions,
  onSuggestionClick,
  topK,
  onTopKChange,
  includeNearby,
  onIncludeNearbyChange,
  showCitations,
  onShowCitationsChange,
}: ChatPanelProps) {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  return (
    <section className="flex flex-1 flex-col">
      <div className="border-b border-slate-200 bg-white px-6 py-4">
        <div className="flex flex-wrap items-center gap-4 text-sm text-slate-600">
          <div className="flex items-center gap-2">
            <span>Top-k</span>
            <input
              type="range"
              min={3}
              max={20}
              value={topK}
              onChange={(e) => onTopKChange(Number(e.target.value))}
            />
            <span className="w-6 text-center">{topK}</span>
          </div>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={includeNearby}
              onChange={(e) => onIncludeNearbyChange(e.target.checked)}
            />
            Nearby passages
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={showCitations}
              onChange={(e) => onShowCitationsChange(e.target.checked)}
            />
            Show citations
          </label>
        </div>
      </div>
      <div className="flex-1 overflow-y-auto bg-slate-50 px-6 py-6">
        {messages.length === 0 && (
          <div className="rounded-lg border border-dashed border-slate-200 bg-white px-6 py-8 text-sm text-slate-500">
            Upload a paper, select it on the left, and ask your first question.
          </div>
        )}
        <div className="space-y-4">
          {messages.map((message, index) => (
            <div
              key={`${message.role}-${index}`}
              className={`max-w-2xl rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm ${
                message.role === "user"
                  ? "ml-auto bg-slate-900 text-white"
                  : "bg-white text-slate-800"
              }`}
            >
              {message.role === "assistant" ? (
                <ReactMarkdown>{message.content}</ReactMarkdown>
              ) : (
                message.content
              )}
            </div>
          ))}
          {sending && (
            <div className="max-w-md rounded-2xl bg-white px-4 py-3 text-sm text-slate-400 shadow-sm">
              Thinking...
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </div>
      <div className="border-t border-slate-200 bg-white px-6 py-4">
        {suggestions.length > 0 && (
          <div className="mb-3 flex flex-wrap gap-2 text-xs text-slate-600">
            {suggestions.map((suggestion) => (
              <button
                key={suggestion}
                onClick={() => onSuggestionClick(suggestion)}
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 hover:bg-slate-100"
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}
        <textarea
          rows={3}
          value={input}
          onChange={(e) => onInputChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              onSend();
            }
          }}
          className="w-full resize-none rounded-lg border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-slate-900"
          placeholder="Ask a question about the paper..."
        />
        <div className="mt-3 flex justify-end">
          <button
            onClick={onSend}
            disabled={sending || !input.trim()}
            className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            Send
          </button>
        </div>
      </div>
    </section>
  );
}
