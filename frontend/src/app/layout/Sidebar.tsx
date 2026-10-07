import React from 'react';
import { NavLink } from 'react-router-dom';

interface SidebarProps {
  pendingIdeasCount?: number;
  pendingVideosCount?: number;
}

export const Sidebar: React.FC<SidebarProps> = ({
  pendingIdeasCount = 0,
  pendingVideosCount = 0,
}) => {
  const navItems = [
    { to: '/', label: 'Tổng quan', icon: 'dashboard' },
    { to: '/ideas', label: 'Duyệt ý tưởng', icon: 'lightbulb', badge: pendingIdeasCount },
    { to: '/video-review', label: 'Duyệt video', icon: 'slideshow', badge: pendingVideosCount },
    { to: '/queue', label: 'Hàng đợi', icon: 'queue_music' },
    { to: '/schedule', label: 'Lịch đăng', icon: 'calendar_month' },
    { to: '/profiles', label: 'Hồ sơ kênh', icon: 'switch_account' },
    { to: '/settings', label: 'Cài đặt', icon: 'settings' },
  ];

  return (
    <aside className="fixed left-0 top-0 h-full w-64 bg-white border-r border-outline-variant/30 z-50 flex flex-col justify-between shadow-[0_1px_8px_rgba(0,0,0,0.02)]">
      {/* Top Header */}
      <div className="flex flex-col">
        <div className="h-16 px-4 border-b border-outline-variant/20 flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-primary flex items-center justify-center text-white shadow-sm flex-shrink-0">
            <span className="material-symbols-outlined text-[22px]">headphones</span>
          </div>
          <div className="flex flex-col min-w-0">
            <span className="font-bold text-sm tracking-tight text-on-surface truncate">
              Audiobook Reels
            </span>
            <span className="text-[11px] text-on-surface-variant truncate">
              Hệ thống duyệt tự động
            </span>
          </div>
        </div>

        {/* Navigation */}
        <div className="p-3">
          <div className="text-[11px] font-bold text-on-surface-variant uppercase tracking-wider px-3 mb-2">
            MENU ĐIỀU HƯỚNG
          </div>
          <nav className="flex flex-col gap-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `flex items-center justify-between px-3 py-2.5 rounded-xl transition-all text-xs font-semibold ${
                    isActive
                      ? 'bg-primary text-white shadow-xs'
                      : 'text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <div className="flex items-center gap-2.5 min-w-0">
                      <span className="material-symbols-outlined text-[20px]">
                        {item.icon}
                      </span>
                      <span className="truncate">{item.label}</span>
                    </div>
                    {item.badge !== undefined && item.badge > 0 && (
                      <span
                        className={`px-1.5 py-0.5 rounded-full text-[10px] font-bold ${
                          isActive
                            ? 'bg-white/20 text-white'
                            : 'bg-primary-fixed text-primary'
                        }`}
                      >
                        {item.badge}
                      </span>
                    )}
                  </>
                )}
              </NavLink>
            ))}
          </nav>
        </div>
      </div>

      {/* Bottom Pipeline Widget */}
      <div className="p-3 border-t border-outline-variant/20 bg-surface-container-low/40">
        <div className="bg-white rounded-xl p-3 flex items-center justify-between border border-outline-variant/30 shadow-xs">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-primary-fixed flex items-center justify-center text-primary flex-shrink-0">
              <span className="material-symbols-outlined text-[18px]">smart_toy</span>
            </div>
            <div className="flex flex-col min-w-0">
              <span className="text-xs font-bold text-on-surface truncate">AI Pipeline</span>
              <span className="text-[11px] text-secondary font-medium truncate">
                Tự động hóa 24/7
              </span>
            </div>
          </div>
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-500 ring-4 ring-emerald-100 animate-pulse flex-shrink-0" />
        </div>
      </div>
    </aside>
  );
};
