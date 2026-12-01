import { useState } from 'react';

export default function ConfirmDialog({ open, onClose, onConfirm, title, message, confirmText = 'Confirm', variant = 'danger' }) {
  if (!open) return null;

  const confirmColor = variant === 'danger'
    ? 'bg-error text-on-error hover:bg-error/80'
    : 'glowing-button text-white';

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div
        className="glass-card rounded-2xl p-8 max-w-md w-full mx-4 relative"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 bg-error/10 rounded-lg">
            <span className="material-symbols-outlined text-error">warning</span>
          </div>
          <h3 className="text-lg font-semibold text-on-surface">{title}</h3>
        </div>
        <p className="text-on-surface-variant text-sm mb-8">{message}</p>
        <div className="flex gap-3 justify-end">
          <button
            onClick={onClose}
            className="px-6 py-2.5 rounded-lg bg-surface-elevated border border-border-glass text-on-surface font-semibold hover:bg-surface-variant transition-all"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className={`px-6 py-2.5 rounded-lg font-semibold transition-all ${confirmColor}`}
          >
            {confirmText}
          </button>
        </div>
      </div>
    </div>
  );
}
