import React from "react";
import { Citation, NearbyItem } from "../lib/api";

interface RightPanelProps {
  citations: Citation[];
  nearby: NearbyItem[];
  showCitations: boolean;
}

export default function RightPanel({
  citations,
  nearby,
  showCitations,
}: RightPanelProps) {
  return (
    <aside className="flex h-full flex-col border-l border-slate-200 bg-white p-4">
      <div className="mb-4 text-xs uppercase tracking-wide text-slate-400">
        Citations
      </div>
      {showCitations ? (
        <div className="space-y-3 overflow-y-auto">
          {citations.length === 0 && (
            <div className="text-sm text-slate-500">
              No citations for this response.
            </div>
          )}
          {citations.map((citation, index) => (
            <details
              key={`${citation.chunk_id}-${index}`}
              className="rounded-lg border border-slate-200 p-3 text-xs"
            >
              <summary className="cursor-pointer font-medium text-slate-700">
                {citation.filename}
                {citation.page_start && (
                  <span className="ml-2 text-slate-400">
                    p.{citation.page_start}
                    {citation.page_end ? `-${citation.page_end}` : ""}
                  </span>
                )}
              </summary>
              <div className="mt-2 text-slate-500">
                Chunk: {citation.chunk_id}
              </div>
              {citation.section && (
                <div className="mt-1 text-slate-500">
                  Section: {citation.section}
                </div>
              )}
            </details>
          ))}
        </div>
      ) : (
        <div className="text-sm text-slate-500">
          Toggle "Show citations" to view sources.
        </div>
      )}

      <div className="mt-6 mb-2 text-xs uppercase tracking-wide text-slate-400">
        Related passages
      </div>
      <div className="space-y-3 overflow-y-auto">
        {nearby.length === 0 && (
          <div className="text-sm text-slate-500">
            No nearby passages yet.
          </div>
        )}
        {nearby.map((item, index) => (
          <div
            key={`${item.chunk_id}-${index}`}
            className="rounded-lg border border-slate-200 p-3 text-xs text-slate-600"
          >
            <div className="font-medium text-slate-700">{item.title}</div>
            <p className="mt-1 text-slate-500">{item.snippet}...</p>
          </div>
        ))}
      </div>
    </aside>
  );
}
