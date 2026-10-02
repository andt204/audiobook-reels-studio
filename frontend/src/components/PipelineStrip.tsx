import React from 'react';

interface PipelineStripProps {
  phase1: number;
  phase2: number;
  phase3: number;
  phase4: number;
}

export const PipelineStrip: React.FC<PipelineStripProps> = ({
  phase1,
  phase2,
  phase3,
  phase4,
}) => {
  const steps = [
    {
      num: 1,
      name: 'Ý tưởng sách',
      desc: 'Trích xuất tóm tắt AI',
      count: phase1,
      icon: 'auto_stories',
      active: phase1 > 0,
      color: 'text-primary bg-primary-fixed',
    },
    {
      num: 2,
      name: 'Tạo video AI',
      desc: 'Muse AI render 9:16',
      count: phase2,
      icon: 'movie_creation',
      active: phase2 > 0,
      color: 'text-secondary bg-secondary-fixed',
    },
    {
      num: 3,
      name: 'Duyệt video',
      desc: 'Chờ kiểm duyệt & caption',
      count: phase3,
      icon: 'fact_check',
      active: phase3 > 0,
      color: 'text-amber-700 bg-amber-100',
    },
    {
      num: 4,
      name: 'Đăng Reels',
      desc: 'Xuất bản tự động',
      count: phase4,
      icon: 'rocket_launch',
      active: true,
      color: 'text-white bg-primary',
    },
  ];

  return (
    <div className="bg-white rounded-xl p-5 border border-outline-variant/30 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-primary text-[20px]">
            account_tree
          </span>
          <h2 className="text-base font-semibold text-on-surface">
            Luồng xuất bản tự động (Pipeline Status)
          </h2>
        </div>
        <span className="text-xs uppercase tracking-wider font-semibold text-on-surface-variant/80">
          TỰ ĐỘNG KÍCH HOẠT CHU KỲ 30 GIÂY
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-3 relative">
        {steps.map((step, idx) => (
          <div
            key={step.num}
            className={`flex items-center justify-between p-3.5 rounded-xl border transition-all ${
              step.active
                ? 'bg-surface-container-low/70 border-outline-variant/40 shadow-xs'
                : 'bg-white border-outline-variant/20 opacity-80'
            }`}
          >
            <div className="flex items-center gap-3 min-w-0">
              <div
                className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 ${step.color}`}
              >
                <span className="material-symbols-outlined text-[20px]">
                  {step.icon}
                </span>
              </div>
              <div className="flex flex-col min-w-0">
                <span className="text-[11px] text-on-surface-variant font-medium">
                  Giai đoạn {step.num}
                </span>
                <span className="text-sm font-semibold text-on-surface truncate">
                  {step.name}
                </span>
                <span className="text-xs text-on-surface-variant truncate">
                  {step.desc}
                </span>
              </div>
            </div>
            <div className="flex items-center gap-1.5 ml-2 flex-shrink-0">
              <span className="px-2 py-0.5 rounded-full bg-surface-container-highest text-xs font-bold text-on-surface">
                {step.count}
              </span>
              {idx < steps.length - 1 && (
                <span className="material-symbols-outlined text-outline-variant/60 text-[18px] hidden md:inline">
                  chevron_right
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
