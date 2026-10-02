import React, { useState } from 'react';

interface ActivityItem {
  id: number;
  title: string;
  channel: string;
  time_ago: string;
  level: 'info' | 'warning' | 'error' | 'success';
}

interface ActivityListProps {
  activities: ActivityItem[];
}

export const ActivityList: React.FC<ActivityListProps> = ({ activities }) => {
  const [filter, setFilter] = useState<'all' | 'error'>('all');

  const filtered = filter === 'all' ? activities : activities.filter((a) => a.level === 'error');

  const dotColors = {
    success: 'bg-emerald-500',
    info: 'bg-primary',
    warning: 'bg-amber-500',
    error: 'bg-rose-500',
  };

  return (
    <div className="bg-white rounded-xl p-5 border border-outline-variant/30 shadow-sm flex flex-col h-full">
      <div className="flex items-center justify-between pb-4 border-b border-outline-variant/20 mb-3">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-primary text-[20px]">
            history
          </span>
          <h2 className="text-base font-semibold text-on-surface">Hoạt động gần đây</h2>
          <span className="text-xs px-2 py-0.5 rounded-full bg-surface-container text-on-surface-variant font-medium">
            {filtered.length} mới nhất
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setFilter(filter === 'all' ? 'error' : 'all')}
            className={`flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium border transition-colors ${
              filter === 'error'
                ? 'bg-rose-50 text-error border-rose-200'
                : 'bg-surface-container-low text-on-surface-variant border-outline-variant/30 hover:bg-surface-container'
            }`}
          >
            <span className="material-symbols-outlined text-[15px]">filter_list</span>
            <span>{filter === 'error' ? 'Đang lọc Lỗi' : 'Bộ lọc nhật ký'}</span>
          </button>
        </div>
      </div>

      <div className="flex flex-col divide-y divide-outline-variant/15 overflow-y-auto max-h-[380px]">
        {filtered.map((item) => (
          <div key={item.id} className="py-3 flex items-start gap-3 hover:bg-surface-container-low/40 px-2 rounded-lg transition-colors">
            <span className={`w-2.5 h-2.5 rounded-full mt-1.5 flex-shrink-0 ${dotColors[item.level]}`} />
            <div className="flex flex-col min-w-0 flex-1">
              <span className="text-sm font-medium text-on-surface leading-snug">
                {item.title}
              </span>
              <span className="text-xs text-on-surface-variant mt-0.5 truncate">
                {item.channel}
              </span>
            </div>
            <span className="text-xs text-on-surface-variant/70 whitespace-nowrap ml-2 flex-shrink-0">
              {item.time_ago}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};
