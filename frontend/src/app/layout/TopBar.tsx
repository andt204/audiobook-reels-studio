import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Profile } from '../../api/types';

interface TopBarProps {
  profiles: Profile[];
  selectedProfileId: number | 'all';
  onSelectProfile: (id: number | 'all') => void;
  cookieRemainingHours?: number;
  onRefresh?: () => void;
  unreadAlertsCount?: number;
}

export const TopBar: React.FC<TopBarProps> = ({
  profiles,
  selectedProfileId,
  onSelectProfile,
  cookieRemainingHours = 7.3,
  onRefresh,
  unreadAlertsCount = 2,
}) => {
  const navigate = useNavigate();
  const [dropdownOpen, setDropdownOpen] = useState(false);

  const selectedProfile =
    selectedProfileId === 'all'
      ? null
      : profiles.find((p) => p.id === selectedProfileId);

  // Cookie badge color
  const getCookieBadge = () => {
    if (cookieRemainingHours <= 0) {
      return {
        label: 'Cookie hết hạn',
        dot: 'bg-rose-500',
        badge: 'bg-rose-50 border-rose-200 text-rose-700',
      };
    }
    if (cookieRemainingHours < 24) {
      return {
        label: `Cookie còn ${cookieRemainingHours.toFixed(1)}h`,
        dot: 'bg-amber-500',
        badge: 'bg-amber-50 border-amber-200 text-amber-700',
      };
    }
    return {
      label: 'Cookie còn hạn',
      dot: 'bg-emerald-500',
      badge: 'bg-emerald-50 border-emerald-200 text-emerald-700',
    };
  };

  const cookieMeta = getCookieBadge();

  return (
    <header className="fixed top-0 left-64 right-0 h-16 bg-white/95 backdrop-blur-md border-b border-outline-variant/20 z-40 flex items-center justify-between px-6 shadow-xs">
      {/* Left side: Profile dropdown & Cookie status */}
      <div className="flex items-center gap-3">
        {/* Profile Dropdown */}
        <div className="relative">
          <button
            onClick={() => setDropdownOpen(!dropdownOpen)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-surface-container-low border border-outline-variant/40 hover:bg-surface-container text-xs font-semibold text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined text-[18px] text-primary">
              auto_stories
            </span>
            <span className="max-w-[200px] truncate">
              {selectedProfile ? selectedProfile.name : 'Tất cả các kênh'}
            </span>
            <span className="material-symbols-outlined text-[18px] text-on-surface-variant">
              expand_more
            </span>
          </button>

          {dropdownOpen && (
            <div className="absolute top-full left-0 mt-1.5 w-64 bg-white rounded-xl shadow-lg border border-outline-variant/30 py-1 z-50 animate-in fade-in-50">
              <button
                onClick={() => {
                  onSelectProfile('all');
                  setDropdownOpen(false);
                }}
                className={`w-full px-3 py-2 text-left text-xs font-semibold flex items-center gap-2 hover:bg-surface-container-low ${
                  selectedProfileId === 'all' ? 'text-primary bg-primary-fixed/20' : 'text-on-surface'
                }`}
              >
                <span className="material-symbols-outlined text-[16px]">apps</span>
                <span>Tất cả các kênh</span>
              </button>
              <div className="border-t border-outline-variant/15 my-1" />
              {profiles.map((p) => (
                <button
                  key={p.id}
                  onClick={() => {
                    onSelectProfile(p.id);
                    setDropdownOpen(false);
                  }}
                  className={`w-full px-3 py-2 text-left text-xs font-semibold flex items-center gap-2 hover:bg-surface-container-low ${
                    selectedProfileId === p.id ? 'text-primary bg-primary-fixed/20' : 'text-on-surface'
                  }`}
                >
                  <span className="material-symbols-outlined text-[16px] text-primary">
                    auto_stories
                  </span>
                  <span className="truncate">{p.name}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Cookie status pill */}
        <div
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-semibold ${cookieMeta.badge}`}
        >
          <span className={`h-2 w-2 rounded-full ${cookieMeta.dot}`} />
          <span>{cookieMeta.label}</span>
        </div>
      </div>

      {/* Right side: Actions */}
      <div className="flex items-center gap-2">
        {/* Refresh button */}
        {onRefresh && (
          <button
            onClick={onRefresh}
            title="Làm mới dữ liệu"
            className="flex items-center gap-1 px-3 py-1.5 rounded-xl border border-outline-variant/40 bg-white text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface text-xs font-medium transition-colors"
          >
            <span className="material-symbols-outlined text-[17px]">refresh</span>
            <span className="hidden sm:inline">Làm mới</span>
          </button>
        )}

        {/* Notification Bell */}
        <button
          onClick={() => navigate('/queue')}
          title="Thông báo hệ thống"
          className="relative p-2 rounded-xl text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface transition-colors"
        >
          <span className="material-symbols-outlined text-[20px]">notifications</span>
          {unreadAlertsCount > 0 && (
            <span className="absolute top-1.5 right-1.5 h-2 w-2 bg-error rounded-full ring-2 ring-white" />
          )}
        </button>

        <div className="h-4 w-px bg-outline-variant/30 mx-1" />

        {/* Avatar to Settings */}
        <button
          onClick={() => navigate('/settings')}
          title="Cài đặt hệ thống"
          className="w-8 h-8 rounded-full bg-primary flex items-center justify-center text-white hover:opacity-90 transition-opacity"
        >
          <span className="material-symbols-outlined text-[18px]">person</span>
        </button>
      </div>
    </header>
  );
};
