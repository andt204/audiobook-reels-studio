import React from 'react';

interface BannerProps {
  type?: 'warning' | 'info' | 'error';
  title?: string;
  message: string;
  actionText?: string;
  onAction?: () => void;
  className?: string;
}

export const Banner: React.FC<BannerProps> = ({
  type = 'warning',
  title,
  message,
  actionText,
  onAction,
  className = '',
}) => {
  const styles = {
    warning: 'bg-amber-50 border-amber-200 text-amber-900',
    info: 'bg-blue-50 border-blue-200 text-blue-900',
    error: 'bg-rose-50 border-rose-200 text-rose-900',
  };

  const icons = {
    warning: 'warning',
    info: 'info',
    error: 'error',
  };

  return (
    <div
      className={`flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-xl border ${styles[type]} ${className}`}
    >
      <div className="flex items-start sm:items-center gap-3">
        <span className="material-symbols-outlined text-[22px] flex-shrink-0">
          {icons[type]}
        </span>
        <div className="text-sm">
          {title && <span className="font-semibold mr-1.5">{title}</span>}
          <span>{message}</span>
        </div>
      </div>
      {actionText && onAction && (
        <button
          onClick={onAction}
          className="flex-shrink-0 px-3 py-1.5 rounded-lg bg-white/80 hover:bg-white text-xs font-semibold shadow-sm border border-current/20 transition-colors self-start sm:self-auto"
        >
          {actionText}
        </button>
      )}
    </div>
  );
};
