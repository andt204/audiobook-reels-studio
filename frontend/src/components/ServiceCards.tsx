import React from 'react';

interface ServiceCardsProps {
  storageUsed: number;
  storageTotal: number;
  videoCount: number;
  geminiStatus: string;
  museWorkerStatus: string;
  publisherStatus: string;
  cookieStatus: string;
  cookieHours: number;
  onRenewCookie?: () => void;
}

export const ServiceCards: React.FC<ServiceCardsProps> = ({
  storageUsed,
  storageTotal,
  videoCount,
  geminiStatus,
  museWorkerStatus,
  publisherStatus,
  cookieStatus,
  cookieHours,
  onRenewCookie,
}) => {
  const percentUsed = Math.round((storageUsed / storageTotal) * 100);

  return (
    <div className="bg-white rounded-xl p-5 border border-outline-variant/30 shadow-sm flex flex-col gap-4">
      <div className="flex items-center justify-between pb-3 border-b border-outline-variant/20">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-secondary text-[20px]">
            dns
          </span>
          <h2 className="text-base font-semibold text-on-surface">Tài nguyên & Dịch vụ</h2>
        </div>
        <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold">
          Tốt
        </span>
      </div>

      {/* Storage meter */}
      <div className="bg-surface-container-low rounded-xl p-3 flex flex-col gap-2">
        <div className="flex items-center justify-between text-xs font-medium">
          <div className="flex items-center gap-1.5 text-on-surface">
            <span className="material-symbols-outlined text-[16px] text-primary">video_library</span>
            <span>Dung lượng video Reels</span>
          </div>
          <span className="font-bold text-on-surface">
            {storageUsed} / {storageTotal} GB
          </span>
        </div>
        <div className="w-full bg-surface-container-highest rounded-full h-2 overflow-hidden">
          <div
            className="bg-primary h-2 rounded-full transition-all"
            style={{ width: `${percentUsed}%` }}
          />
        </div>
        <div className="flex items-center justify-between text-[11px] text-on-surface-variant">
          <span>Đang lưu trữ {videoCount} clips</span>
          <span>Còn trống {(storageTotal - storageUsed).toFixed(1)} GB</span>
        </div>
      </div>

      {/* Service list */}
      <div className="flex flex-col gap-2.5">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-on-surface-variant">
          Tình trạng tích hợp API & Worker
        </span>

        {/* Gemini */}
        <div className="flex items-center justify-between py-1 text-xs">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            <div className="flex flex-col">
              <span className="font-semibold text-on-surface">Gemini API (Google AI)</span>
              <span className="text-[11px] text-on-surface-variant">Độ trễ: 240ms • Flash 2.5</span>
            </div>
          </div>
          <span className="font-semibold text-emerald-700">{geminiStatus}</span>
        </div>

        {/* Muse Worker */}
        <div className="flex items-center justify-between py-1 text-xs">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            <div className="flex flex-col">
              <span className="font-semibold text-on-surface">Muse AI Worker</span>
              <span className="text-[11px] text-on-surface-variant">Playwright Automation 2 luồng</span>
            </div>
          </div>
          <span className="font-semibold text-emerald-700">{museWorkerStatus}</span>
        </div>

        {/* Publisher */}
        <div className="flex items-center justify-between py-1 text-xs">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            <div className="flex flex-col">
              <span className="font-semibold text-on-surface">Bộ tự động đăng Reels</span>
              <span className="text-[11px] text-on-surface-variant">Facebook / Instagram Page</span>
            </div>
          </div>
          <span className="font-semibold text-emerald-700">{publisherStatus}</span>
        </div>
      </div>

      {/* Cookie box */}
      <div className="mt-1 p-3 rounded-xl bg-amber-50 border border-amber-200 flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-900">
            <span className="material-symbols-outlined text-[16px] text-amber-600">cookie</span>
            <span>Phiên Muse AI</span>
          </div>
          <span className="px-2 py-0.5 rounded-full bg-amber-200/60 text-amber-900 text-[11px] font-bold">
            {cookieStatus}
          </span>
        </div>
        <p className="text-xs text-amber-800 leading-relaxed">
          Phiên làm việc còn hiệu lực <strong>{cookieHours} giờ</strong>. Hãy cấp lại cookie để tránh gián đoạn tiến trình render tự động.
        </p>
        {onRenewCookie && (
          <button
            onClick={onRenewCookie}
            className="w-full mt-1 py-1.5 px-3 rounded-lg bg-white border border-amber-300 text-xs font-semibold text-amber-900 hover:bg-amber-100/50 shadow-xs transition-colors"
          >
            Tải lên Cookie mới
          </button>
        )}
      </div>
    </div>
  );
};
