import React, { useState } from "react";
import { generateCode } from "../lib/api";

export default function CodePanel() {
  const [prompt, setPrompt] = useState("");
  const [language, setLanguage] = useState("python");
  const [result, setResult] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleGenerate = async () => {
    if (!prompt.trim()) return;
    setLoading(true);
    setError("");
    try {
      const response = await generateCode({ prompt, language });
      setResult(response.answer);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="flex flex-1 flex-col">
      <div className="border-b border-slate-200 bg-white px-6 py-4">
        <h2 className="text-sm font-semibold text-slate-700">
          Code Assistant
        </h2>
        <p className="text-xs text-slate-500">
          Ask for math or utility snippets and get code directly.
        </p>
      </div>
      <div className="flex-1 space-y-4 overflow-y-auto px-6 py-6">
        <div>
          <label className="text-xs text-slate-500">Language</label>
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="mt-1 w-full rounded-md border border-slate-200 px-3 py-2 text-sm"
          >
            <option value="python">Python</option>
            <option value="javascript">JavaScript</option>
            <option value="typescript">TypeScript</option>
          </select>
        </div>
        <div>
          <label className="text-xs text-slate-500">Prompt</label>
          <textarea
            rows={4}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="e.g., find the average of a list of numbers"
            className="mt-1 w-full resize-none rounded-md border border-slate-200 px-3 py-2 text-sm"
          />
        </div>
        <button
          onClick={handleGenerate}
          disabled={loading}
          className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:bg-slate-300"
        >
          {loading ? "Generating..." : "Generate Code"}
        </button>
        {error && <div className="text-sm text-red-600">{error}</div>}
        {result && (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs text-slate-500">Generated code</span>
              <button
                onClick={() => navigator.clipboard.writeText(result)}
                className="rounded-md border border-slate-200 bg-white px-2 py-1 text-xs text-slate-600 hover:bg-slate-100"
              >
                Copy
              </button>
            </div>
            <pre className="max-h-64 overflow-auto whitespace-pre-wrap text-xs text-slate-700">
{result}
            </pre>
          </div>
        )}
      </div>
    </section>
  );
}
