import React from "react";
import { PaperInfo } from "../lib/api";

interface SidebarProps {
  papers: PaperInfo[];
  selectedPaperId: string | null;
  onSelect: (paperId: string | null) => void;
  onUpload: (file: File) => void;
  uploading: boolean;
}

export default function Sidebar({
  papers,
  selectedPaperId,
  onSelect,
  onUpload,
  uploading,
}: SidebarProps) {
  return (
    <aside className="flex h-full w-full flex-col border-r border-slate-200 bg-white p-4">
      <div className="mb-6">
        <h1 className="text-lg font-semibold">Research Paper Chatbot</h1>
        <p className="text-xs text-slate-500">
          Upload papers and ask grounded questions.
        </p>
      </div>
      <label className="mb-4 inline-flex cursor-pointer items-center justify-center rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100">
        <input
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) onUpload(file);
          }}
          disabled={uploading}
        />
        {uploading ? "Uploading..." : "Upload PDF"}
      </label>
      <div className="mb-2 text-xs uppercase tracking-wide text-slate-400">
        Papers
      </div>
      <button
        onClick={() => onSelect(null)}
        className={`mb-2 rounded-md px-3 py-2 text-left text-sm ${
          selectedPaperId === null
            ? "bg-slate-900 text-white"
            : "hover:bg-slate-100"
        }`}
      >
        All papers
      </button>
      <div className="flex-1 overflow-y-auto">
        {papers.map((paper) => (
          <button
            key={paper.paper_id}
            onClick={() => onSelect(paper.paper_id)}
            className={`mb-2 w-full rounded-md px-3 py-2 text-left text-sm ${
              selectedPaperId === paper.paper_id
                ? "bg-slate-900 text-white"
                : "hover:bg-slate-100"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="truncate">{paper.filename}</span>
              <span
                className={`ml-2 rounded-full px-2 py-0.5 text-[10px] uppercase ${
                  paper.status === "Ready"
                    ? "bg-emerald-100 text-emerald-700"
                    : paper.status === "Processing"
                    ? "bg-amber-100 text-amber-700"
                    : "bg-red-100 text-red-700"
                }`}
              >
                {paper.status}
              </span>
            </div>
            {paper.error && (
              <div className="mt-1 text-xs text-red-500">{paper.error}</div>
            )}
          </button>
        ))}
      </div>
    </aside>
  );
}
