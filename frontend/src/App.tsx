import React, { useEffect, useState } from "react";
import ChatPanel, { ChatMessage } from "./components/ChatPanel";
import RightPanel from "./components/RightPanel";
import Sidebar from "./components/Sidebar";
import Toast from "./components/Toast";
import {
  chat,
  ChatResponse,
  getSuggestions,
  listPapers,
  PaperInfo,
  uploadPaper,
} from "./lib/api";

export default function App() {
  const [papers, setPapers] = useState<PaperInfo[]>([]);
  const [selectedPaperId, setSelectedPaperId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [topK, setTopK] = useState(8);
  const [includeNearby, setIncludeNearby] = useState(true);
  const [showCitations, setShowCitations] = useState(true);
  const [lastResponse, setLastResponse] = useState<ChatResponse | null>(null);
  const [error, setError] = useState("");
  const [suggestions, setSuggestions] = useState<string[]>([]);

  const loadPapers = async () => {
    try {
      const data = await listPapers();
      setPapers(data);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  useEffect(() => {
    loadPapers();
    const interval = setInterval(loadPapers, 5000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const loadSuggestions = async () => {
      if (!selectedPaperId) {
        setSuggestions([]);
        return;
      }
      try {
        const data = await getSuggestions(selectedPaperId, 6);
        setSuggestions(data.suggestions);
      } catch (err) {
        setSuggestions([]);
      }
    };
    loadSuggestions();
  }, [selectedPaperId]);

  const handleUpload = async (file: File) => {
    try {
      setUploading(true);
      await uploadPaper(file);
      await loadPapers();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setUploading(false);
    }
  };

  const handleSend = async () => {
    if (!input.trim()) return;
    const userMessage: ChatMessage = { role: "user", content: input.trim() };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setSending(true);
    try {
      const response = await chat({
        paper_id: selectedPaperId,
        message: userMessage.content,
        top_k: topK,
        include_nearby: includeNearby,
      });
      const assistantMessage: ChatMessage = {
        role: "assistant",
        content: response.answer,
      };
      setMessages((prev) => [...prev, assistantMessage]);
      setLastResponse(response);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden">
      <div className="w-72">
        <Sidebar
          papers={papers}
          selectedPaperId={selectedPaperId}
          onSelect={setSelectedPaperId}
          onUpload={handleUpload}
          uploading={uploading}
        />
      </div>
      <div className="flex-1">
        <ChatPanel
          messages={messages}
          input={input}
          onInputChange={setInput}
          onSend={handleSend}
          sending={sending}
          suggestions={suggestions}
          onSuggestionClick={(text) => {
            setInput(text);
          }}
          topK={topK}
          onTopKChange={setTopK}
          includeNearby={includeNearby}
          onIncludeNearbyChange={setIncludeNearby}
          showCitations={showCitations}
          onShowCitationsChange={setShowCitations}
        />
      </div>
      <div className="w-80">
        <RightPanel
          citations={lastResponse?.citations ?? []}
          nearby={lastResponse?.nearby ?? []}
          showCitations={showCitations}
        />
      </div>
      <Toast message={error} onClose={() => setError("")} />
    </div>
  );
}
