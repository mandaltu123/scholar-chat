import React from "react";

interface ToastProps {
  message: string;
  onClose: () => void;
}

export default function Toast({ message, onClose }: ToastProps) {
  if (!message) return null;
  return (
    <div className="fixed bottom-6 right-6 z-50 rounded-lg bg-red-600 px-4 py-3 text-sm text-white shadow-lg">
      <div className="flex items-center gap-3">
        <span>{message}</span>
        <button
          onClick={onClose}
          className="rounded px-2 py-1 text-xs uppercase tracking-wide hover:bg-red-500"
        >
          Close
        </button>
      </div>
    </div>
  );
}
