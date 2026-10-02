import React from 'react';
import { useToast } from '../../hooks/useToast';

export const Toast: React.FC = () => {
  const { toasts, dismiss } = useToast();

  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none">
      {toasts.map((toast) => {
        const typeStyles = {
          success: 'bg-emerald-900/90 text-white border-emerald-700',
          error: 'bg-rose-900/90 text-white border-rose-700',
          warning: 'bg-amber-900/90 text-white border-amber-700',
          info: 'bg-slate-900/90 text-white border-slate-700',
        }[toast.type || 'info'];

        const icon = {
          success: 'check_circle',
          error: 'error',
          warning: 'warning',
          info: 'info',
        }[toast.type || 'info'];

        return (
          <div
            key={toast.id}
            className={`pointer-events-auto flex items-center justify-between gap-3 p-3.5 rounded-xl border shadow-xl backdrop-blur-md text-xs font-medium animate-in slide-in-from-bottom-5 duration-200 ${typeStyles}`}
          >
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="material-symbols-outlined text-[20px] flex-shrink-0">
                {icon}
              </span>
              <span className="truncate">{toast.title}</span>
            </div>

            <div className="flex items-center gap-2 flex-shrink-0">
              {toast.actionLabel && toast.onAction && (
                <button
                  onClick={() => {
                    toast.onAction!();
                    dismiss(toast.id);
                  }}
                  className="px-2 py-0.5 rounded bg-white/20 hover:bg-white/30 text-[11px] font-bold text-white transition-colors"
                >
                  {toast.actionLabel}
                </button>
              )}
              <button
                onClick={() => dismiss(toast.id)}
                className="opacity-70 hover:opacity-100"
              >
                <span className="material-symbols-outlined text-[16px]">close</span>
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
};
