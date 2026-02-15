import React from "react";
import { ProductItem } from "../lib/api";

interface ProductDetailsPanelProps {
  product: ProductItem | null;
  suggestions: ProductItem[];
  onSelectSuggestion: (item: ProductItem) => void;
}

export default function ProductDetailsPanel({
  product,
  suggestions,
  onSelectSuggestion,
}: ProductDetailsPanelProps) {
  return (
    <aside className="flex h-full flex-col border-l border-slate-200 bg-white p-4">
      <div className="mb-4 text-xs uppercase tracking-wide text-slate-400">
        Product Details
      </div>
      {product ? (
        <div className="space-y-2 text-sm text-slate-600">
          <div className="font-semibold text-slate-800">{product.title}</div>
          <div>{product.category}</div>
          <div>{product.brand || "Unknown brand"}</div>
          <div>
            {product.price ? `$${product.price.toFixed(2)}` : "Price unavailable"}
          </div>
          <div>{product.rating ?? "Rating unavailable"}</div>
          {product.keywords && (
            <div className="text-xs text-slate-500">
              Tags: {product.keywords}
            </div>
          )}
        </div>
      ) : (
        <div className="text-sm text-slate-500">
          Select a product to see details.
        </div>
      )}

      <div className="mt-6 mb-2 text-xs uppercase tracking-wide text-slate-400">
        Customers also bought
      </div>
      {suggestions.length === 0 ? (
        <div className="text-sm text-slate-500">
          No suggestions yet. Search or select a product.
        </div>
      ) : (
        <div className="space-y-3 overflow-y-auto">
          {suggestions.map((item) => (
            <button
              key={item.product_id}
              onClick={() => onSelectSuggestion(item)}
              className="w-full rounded-lg border border-slate-200 p-3 text-left text-xs text-slate-600 hover:bg-slate-50"
            >
              <div className="font-medium text-slate-800">{item.title}</div>
              <div className="text-slate-500">{item.category}</div>
              <div className="text-slate-500">
                {item.price ? `$${item.price.toFixed(2)}` : "Price unavailable"}
              </div>
            </button>
          ))}
        </div>
      )}
    </aside>
  );
}
