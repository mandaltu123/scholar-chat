import React, { useEffect, useState } from "react";
import ChatPanel, { ChatMessage } from "./components/ChatPanel";
import CodePanel from "./components/CodePanel";
import ProductPanel from "./components/ProductPanel";
import ProductDetailsPanel from "./components/ProductDetailsPanel";
import RightPanel from "./components/RightPanel";
import Sidebar from "./components/Sidebar";
import Toast from "./components/Toast";
import {
  chat,
  ChatResponse,
  getSuggestions,
  listPapers,
  PaperInfo,
  ProductItem,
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
  const [activeView, setActiveView] = useState<"chat" | "code" | "products">(
    "chat"
  );
  const [selectedProduct, setSelectedProduct] = useState<ProductItem | null>(
    null
  );
  const [productSuggestions, setProductSuggestions] = useState<ProductItem[]>(
    []
  );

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
      <div className="flex flex-1 flex-col">
        <div className="border-b border-slate-200 bg-white px-6 py-3">
          <div className="flex gap-2 text-sm">
            <button
              onClick={() => setActiveView("chat")}
              className={`rounded-md px-3 py-1 ${
                activeView === "chat"
                  ? "bg-slate-900 text-white"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              OCR
            </button>
            <button
              onClick={() => setActiveView("code")}
              className={`rounded-md px-3 py-1 ${
                activeView === "code"
                  ? "bg-slate-900 text-white"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              Code Generator
            </button>
            <button
              onClick={() => setActiveView("products")}
              className={`rounded-md px-3 py-1 ${
                activeView === "products"
                  ? "bg-slate-900 text-white"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              Product Search
            </button>
          </div>
        </div>
        {activeView === "chat" ? (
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
        ) : activeView === "code" ? (
          <CodePanel />
        ) : (
          <ProductPanel
            selectedProduct={selectedProduct}
            onSelectProduct={setSelectedProduct}
            onSuggestionsChange={setProductSuggestions}
          />
        )}
      </div>
      <div className="w-80">
        {activeView === "chat" ? (
          <RightPanel
            citations={lastResponse?.citations ?? []}
            nearby={lastResponse?.nearby ?? []}
            showCitations={showCitations}
          />
        ) : activeView === "products" ? (
          <ProductDetailsPanel
            product={selectedProduct}
            suggestions={productSuggestions}
            onSelectSuggestion={setSelectedProduct}
          />
        ) : (
          <div className="flex h-full items-center justify-center border-l border-slate-200 bg-white text-sm text-slate-400">
            Code output appears in the main panel.
          </div>
        )}
      </div>
      <Toast message={error} onClose={() => setError("")} />
    </div>
  );
}
