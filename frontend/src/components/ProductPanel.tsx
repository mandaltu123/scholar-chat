import React, { useEffect, useState } from "react";
import {
  alsoBought,
  listProducts,
  ProductItem,
  searchProducts,
  uploadProductsCsv,
  uploadCopurchasesCsv,
} from "../lib/api";

interface ProductPanelProps {
  selectedProduct: ProductItem | null;
  onSelectProduct: (product: ProductItem | null) => void;
  onSuggestionsChange: (items: ProductItem[]) => void;
}

export default function ProductPanel({
  selectedProduct,
  onSelectProduct,
  onSuggestionsChange,
}: ProductPanelProps) {
  const [items, setItems] = useState<ProductItem[]>([]);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(false);
  const [query, setQuery] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<string>("");
  const [errorsSample, setErrorsSample] = useState<string>("");
  const [copurchaseUploading, setCopurchaseUploading] = useState(false);
  const [copurchaseResult, setCopurchaseResult] = useState("");

  const debouncedQuery = useDebounced(query, 300);

  const loadProducts = async () => {
    setLoading(true);
    try {
      const response = debouncedQuery
        ? await searchProducts(debouncedQuery, page, pageSize)
        : await listProducts(page, pageSize);
      setItems(response.items);
      setTotalPages(response.total_pages);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
  }, [page, pageSize, debouncedQuery]);

  useEffect(() => {
    const fetchSuggestions = async () => {
      if (selectedProduct?.product_id) {
        const results = await alsoBought({
          product_id: selectedProduct.product_id,
        });
        onSuggestionsChange(results);
        return;
      }
      if (debouncedQuery) {
        const results = await alsoBought({ q: debouncedQuery });
        onSuggestionsChange(results);
        return;
      }
      onSuggestionsChange([]);
    };
    fetchSuggestions();
  }, [selectedProduct, debouncedQuery, onSuggestionsChange]);

  const handleUpload = async (file: File) => {
    setUploading(true);
    setUploadResult("");
    setErrorsSample("");
    try {
      const result = await uploadProductsCsv(file);
      setUploadResult(
        `Inserted ${result.inserted} of ${result.total} rows. Skipped ${result.skipped}.`
      );
      if (result.errors_sample?.length) {
        setErrorsSample(JSON.stringify(result.errors_sample, null, 2));
      }
      setPage(1);
      await loadProducts();
    } catch (err) {
      setUploadResult((err as Error).message);
    } finally {
      setUploading(false);
    }
  };

  const handleCopurchaseUpload = async (file: File) => {
    setCopurchaseUploading(true);
    setCopurchaseResult("");
    try {
      const data = await uploadCopurchasesCsv(file);
      setCopurchaseResult(
        `Co-purchase rows: inserted ${data.inserted} of ${data.total}, skipped ${data.skipped}.`
      );
    } catch (err) {
      setCopurchaseResult((err as Error).message);
    } finally {
      setCopurchaseUploading(false);
    }
  };

  return (
    <section className="flex flex-1 flex-col">
      <div className="border-b border-slate-200 bg-white px-6 py-4">
        <div className="flex flex-wrap items-center gap-4">
          <label className="inline-flex cursor-pointer items-center justify-center rounded-md border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700 hover:bg-slate-100">
            <input
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleUpload(file);
              }}
              disabled={uploading}
            />
            {uploading ? "Uploading..." : "Upload CSV"}
          </label>
          <label className="inline-flex cursor-pointer items-center justify-center rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-600 hover:bg-slate-50">
            <input
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleCopurchaseUpload(file);
              }}
              disabled={copurchaseUploading}
            />
            {copurchaseUploading ? "Uploading..." : "Upload Co-Purchase CSV"}
          </label>
          <input
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(1);
            }}
            placeholder="Search products..."
            className="min-w-[220px] flex-1 rounded-md border border-slate-200 px-3 py-2 text-sm"
          />
        </div>
        {uploadResult && (
          <div className="mt-2 text-xs text-slate-500">{uploadResult}</div>
        )}
        {copurchaseResult && (
          <div className="mt-1 text-xs text-slate-500">{copurchaseResult}</div>
        )}
        {errorsSample && (
          <pre className="mt-2 max-h-24 overflow-auto rounded-md bg-slate-50 p-2 text-[10px] text-slate-500">
{errorsSample}
          </pre>
        )}
      </div>

      <div className="flex-1 overflow-y-auto px-6 py-6">
        {loading ? (
          <div className="text-sm text-slate-500">Loading...</div>
        ) : items.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-200 bg-white px-6 py-8 text-sm text-slate-500">
            No products found. Upload a CSV to begin.
          </div>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Brand</th>
                  <th className="px-4 py-3">Price</th>
                  <th className="px-4 py-3">Rating</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr
                    key={item.product_id}
                    className={`cursor-pointer border-t ${
                      selectedProduct?.product_id === item.product_id
                        ? "bg-slate-100"
                        : "hover:bg-slate-50"
                    }`}
                    onClick={() => onSelectProduct(item)}
                  >
                    <td className="px-4 py-3 font-medium text-slate-700">
                      {item.title}
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {item.category}
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {item.brand || "-"}
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {item.price ? `$${item.price.toFixed(2)}` : "-"}
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {item.rating ?? "-"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="border-t border-slate-200 bg-white px-6 py-3">
        <div className="flex items-center justify-between text-sm text-slate-600">
          <div>
            Page {page} of {totalPages}
          </div>
          <div className="flex items-center gap-2">
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value));
                setPage(1);
              }}
              className="rounded-md border border-slate-200 px-2 py-1 text-sm"
            >
              {[10, 20, 50].map((size) => (
                <option key={size} value={size}>
                  {size}/page
                </option>
              ))}
            </select>
            <button
              onClick={() => setPage(Math.max(1, page - 1))}
              disabled={page <= 1}
              className="rounded-md border border-slate-200 px-2 py-1 text-sm disabled:text-slate-300"
            >
              Prev
            </button>
            <button
              onClick={() => setPage(Math.min(totalPages, page + 1))}
              disabled={page >= totalPages}
              className="rounded-md border border-slate-200 px-2 py-1 text-sm disabled:text-slate-300"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}

function useDebounced<T>(value: T, delay: number) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);
  return debounced;
}
