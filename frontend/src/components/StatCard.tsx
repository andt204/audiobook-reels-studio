import React from 'react';

interface StatCardProps {
  title: string;
  value: string | number;
  unit?: string;
  icon: string;
  colorScheme?: 'primary' | 'secondary' | 'amber' | 'rose';
  bottomBadge?: string;
  bottomBadgeIcon?: string;
  bottomActionText?: string;
  onBottomAction?: () => void;
  progressPercent?: number;
  subtitle?: string;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  unit,
  icon,
  colorScheme = 'primary',
  bottomBadge,
  bottomBadgeIcon,
  bottomActionText,
  onBottomAction,
  progressPercent,
  subtitle,
}) => {
  const schemeStyles = {
    primary: {
      bgIcon: 'bg-primary-fixed text-primary',
      blur: 'bg-primary-fixed/20 group-hover:bg-primary-fixed/40',
      value: 'text-primary',
      badge: 'bg-primary-fixed-dim/30 text-on-primary-fixed',
    },
    secondary: {
      bgIcon: 'bg-secondary-fixed/50 text-secondary',
      blur: 'bg-secondary-fixed/20 group-hover:bg-secondary-fixed/40',
      value: 'text-secondary',
      badge: 'bg-secondary-container/50 text-on-secondary-container',
    },
    amber: {
      bgIcon: 'bg-amber-100 text-amber-700',
      blur: 'bg-amber-100/30 group-hover:bg-amber-100/50',
      value: 'text-on-surface',
      badge: 'bg-surface-container-highest text-on-surface',
    },
    rose: {
      bgIcon: 'bg-rose-100 text-error',
      blur: 'bg-rose-100/30 group-hover:bg-rose-100/50',
      value: 'text-error',
      badge: 'bg-error-container text-on-error-container',
    },
  }[colorScheme];

  return (
    <div className="bg-white rounded-xl p-space-md shadow-sm hover:shadow-md transition-all flex flex-col justify-between relative overflow-hidden group border border-outline-variant/20">
      <div
        className={`absolute -right-4 -top-4 w-24 h-24 rounded-full blur-2xl transition-all ${schemeStyles.blur}`}
      />
      <div className="flex items-start justify-between relative z-10">
        <div className="flex flex-col">
          <span className="text-xs text-on-surface-variant font-medium">{title}</span>
          <div className="flex items-baseline gap-2 mt-2">
            <span className={`text-2xl font-bold tracking-tight ${schemeStyles.value}`}>
              {value}
            </span>
            {unit && <span className="text-xs text-on-surface-variant">{unit}</span>}
          </div>
        </div>
        <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${schemeStyles.bgIcon}`}>
          <span className="material-symbols-outlined text-[22px]">{icon}</span>
        </div>
      </div>

      {progressPercent !== undefined ? (
        <div className="mt-3 flex flex-col gap-1.5 bg-surface-container-low/60 -mx-space-md -mb-space-md px-space-md py-2 relative z-10">
          <div className="flex items-center justify-between text-xs">
            <span className="text-on-surface-variant">Tiến độ ngày</span>
            <span className="font-bold text-secondary">{progressPercent}%</span>
          </div>
          <div className="w-full bg-surface-container-highest rounded-full h-1.5 overflow-hidden">
            <div
              className="bg-secondary h-1.5 rounded-full transition-all"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
          {subtitle && (
            <span className="text-[11px] text-on-surface-variant/80 truncate">{subtitle}</span>
          )}
        </div>
      ) : (
        <div className="mt-4 pt-3 flex items-center justify-between bg-surface-container-low/60 -mx-space-md -mb-space-md px-space-md py-2.5 relative z-10">
          {bottomBadge && (
            <span
              className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold ${schemeStyles.badge}`}
            >
              {bottomBadgeIcon && (
                <span className="material-symbols-outlined text-[13px]">{bottomBadgeIcon}</span>
              )}
              {bottomBadge}
            </span>
          )}
          {bottomActionText && (
            <span
              onClick={onBottomAction}
              className="text-xs text-primary font-medium hover:underline cursor-pointer ml-auto"
            >
              {bottomActionText}
            </span>
          )}
        </div>
      )}
    </div>
  );
};
