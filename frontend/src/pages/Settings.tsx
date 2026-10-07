import React, { useState, useEffect } from 'react';
import {
  useSettings,
  useUpdateSettings,
  useUploadCookie,
  useCleanupStorage,
  useTestService,
} from '../api/hooks/useSettings';
import { SettingsResponse } from '../api/types';
import { showToast } from '../hooks/useToast';
import { ScheduleWorkspace } from '../components/ScheduleWorkspace';
import { DailyVideoLimits } from '../components/DailyVideoLimits';

const DEFAULT_SETTINGS_STATE: SettingsResponse = {
  pipeline: {
    auto_mode: false,
    max_concurrent: 2,
    video_timeout_min: 15,
    action_delay_min: 2,
    action_delay_max: 6,
  },
  review: {
    summary_remind_hours: 12,
    summary_expire_days: 3,
    max_reject_streak: 3,
    max_video_regen: 2,
  },
  storage: {
    auto_cleanup_days: 7,
    video_folder_size_mb: 0.0,
    max_storage_mb: 100000.0,
  },
  muse_session_valid: true,
  muse_cookie_expiry: undefined,
  gemini_connected: true,
  telegram_connected: true,
  telegram_chat_id: '',
  pipeline_paused: false,
};

export const Settings: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'pipeline' | 'review' | 'connection' | 'storage' | 'schedule'>('pipeline');
  const { data: serverSettings, isLoading } = useSettings();
  const [settings, setSettings] = useState<SettingsResponse>(DEFAULT_SETTINGS_STATE);

  useEffect(() => {
    if (serverSettings) {
      setSettings(serverSettings);
    }
  }, [serverSettings]);

  const updateMutation = useUpdateSettings();
  const uploadCookieMutation = useUploadCookie();
  const cleanupMutation = useCleanupStorage();
  const testMutation = useTestService();

  const subNav = [
    { key: 'pipeline', label: 'Pipeline tự động', icon: 'account_tree' },
    { key: 'schedule', label: 'Lịch đăng', icon: 'calendar_month' },
    { key: 'review', label: 'Duyệt & Kiểm duyệt', icon: 'fact_check' },
    { key: 'connection', label: 'Kết nối dịch vụ', icon: 'hub' },
    { key: 'storage', label: 'Lưu trữ & Dọn dẹp', icon: 'inventory_2' },
  ];

  const handleSaveAll = () => {
    updateMutation.mutate(settings);
  };

  const handleTestGemini = () => {
    testMutation.mutate('gemini');
  };

  const handleTestTelegram = () => {
    testMutation.mutate('telegram');
  };

  const handleCleanup = () => {
    cleanupMutation.mutate(settings.storage.auto_cleanup_days);
  };

  const handleCookieDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      uploadCookieMutation.mutate(file);
    }
  };

  const handleCookieFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      uploadCookieMutation.mutate(file);
    }
  };

  return (
    <div className="p-6 md:p-8 flex flex-col gap-6 max-w-[1300px] mx-auto w-full pb-28">
      {/* Header */}
      <div className="flex flex-col gap-1 pb-4 border-b border-outline-variant/20">
        <h1 className="text-2xl font-bold text-on-surface tracking-tight">Cài đặt hệ thống</h1>
        <p className="text-xs text-on-surface-variant">
          Quản lý tham số tự động hóa, giới hạn vòng đời dữ liệu và cấu hình kết nối AI.
        </p>
      </div>

      {/* 2-Column Layout */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-6 items-start">
        {/* Left Sub-nav (4 cols) */}
        <div className="md:col-span-4 bg-white rounded-xl p-2 border border-outline-variant/30 shadow-xs flex flex-col gap-1">
          {subNav.map((tab) => {
            const isActive = activeTab === tab.key;
            return (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key as any)}
                className={`flex items-center gap-3 px-3.5 py-3 rounded-lg text-xs font-semibold text-left transition-colors ${
                  isActive
                    ? 'bg-primary text-white shadow-xs'
                    : 'text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface'
                }`}
              >
                <span className="material-symbols-outlined text-[18px]">
                  {tab.icon}
                </span>
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {/* Right Active Card (8 cols) */}
        <div className="md:col-span-8 flex flex-col gap-6">
          {isLoading && !serverSettings && (
            <div className="p-8 text-center text-xs text-on-surface-variant">
              Đang tải cấu hình cài đặt...
            </div>
          )}

          {/* TAB 1: PIPELINE */}
          {activeTab === 'schedule' && <ScheduleWorkspace settings />}
          {activeTab === 'pipeline' && (
            <div className="bg-white rounded-xl p-6 border border-outline-variant/30 shadow-xs flex flex-col gap-5">
              <div className="flex items-center gap-2 pb-3 border-b border-outline-variant/20">
                <span className="material-symbols-outlined text-primary text-[20px]">
                  account_tree
                </span>
                <h3 className="text-base font-bold text-on-surface">Tham số Pipeline tự động</h3>
              </div>

              {/* Auto mode toggle */}
              <label className="flex flex-col gap-2 text-sm">
                <span className="font-bold">Chế độ đăng mặc định cho hồ sơ chưa cấu hình lịch</span>
                <select value={settings.pipeline.publish_mode || 'app'} onChange={e => setSettings({...settings,pipeline:{...settings.pipeline,publish_mode:e.target.value as 'app'|'manual'}})} className="border rounded-lg p-2">
                  <option value="app">App tự đăng theo lịch (máy cần bật)</option>
                  <option value="manual">Chỉ xếp lịch, chưa tự đăng</option>
                </select>
                <span className="text-xs text-on-surface-variant">Để giao lịch theo đợt cho Muse hoặc đổi khung giờ từng kênh, mở tab Lịch đăng. Mặc định giờ Việt Nam: sáng 06:45–07:30, tối 20:00–21:15; tối đa một bài mỗi khung. Duyệt chỉ xếp lịch. Khung lỡ được chuyển sang tương lai, không đăng bù dồn.</span>
              </label>
              <div className="flex items-center justify-between p-3.5 rounded-xl bg-surface-container-low border border-outline-variant/30">
                <div className="flex flex-col">
                  <span className="text-xs font-bold text-on-surface">Chế độ tự động hoàn toàn</span>
                  <span className="text-[11px] text-on-surface-variant">
                    Tự động tạo video ngay sau khi ý tưởng được duyệt
                  </span>
                </div>
                <input
                  type="checkbox"
                  checked={settings.pipeline.auto_mode}
                  onChange={(e) =>
                    setSettings({
                      ...settings,
                      pipeline: { ...settings.pipeline, auto_mode: e.target.checked },
                    })
                  }
                  className="h-5 w-5 text-primary rounded border-outline-variant/40 focus:ring-primary cursor-pointer"
                />
              </div>

              {/* Max concurrent renders */}
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-bold text-on-surface">
                  Số video render song song tối đa
                </label>
                <input
                  type="number"
                  value={settings.pipeline.max_concurrent}
                  onChange={(e) =>
                    setSettings({
                      ...settings,
                      pipeline: { ...settings.pipeline, max_concurrent: Number(e.target.value) },
                    })
                  }
                  className="px-3 py-2 text-xs border border-outline-variant/40 rounded-lg focus:outline-none w-32"
                />
                <span className="text-[11px] text-on-surface-variant">
                  Khuyến nghị: 2 tác vụ để tránh checkpoint trình duyệt trên Muse AI.
                </span>
              </div>

              <DailyVideoLimits />

              {/* Video Timeout */}
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-bold text-on-surface">
                  Thời gian chờ tối đa cho 1 video (phút)
                </label>
                <input
                  type="number"
                  value={settings.pipeline.video_timeout_min}
                  onChange={(e) =>
                    setSettings({
                      ...settings,
                      pipeline: { ...settings.pipeline, video_timeout_min: Number(e.target.value) },
                    })
                  }
                  className="px-3 py-2 text-xs border border-outline-variant/40 rounded-lg focus:outline-none w-32"
                />
                <span className="text-[11px] text-on-surface-variant">
                  Nếu quá thời gian này mà Muse AI chưa phản hồi, job sẽ đánh dấu là timeout lỗi.
                </span>
              </div>

              {/* Action Delay Range */}
              <div className="flex flex-col gap-1.5">
                <label className="text-xs font-bold text-on-surface">
                  Khoảng nghỉ ngẫu nhiên giữa các thao tác (giây)
                </label>
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-1.5 flex-1">
                    <span className="text-xs text-on-surface-variant">Tối thiểu:</span>
                    <input
                      type="number"
                      value={settings.pipeline.action_delay_min}
                      onChange={(e) =>
                        setSettings({
                          ...settings,
                          pipeline: {
                            ...settings.pipeline,
                            action_delay_min: Number(e.target.value),
                          },
                        })
                      }
                      className="w-20 px-2.5 py-1 text-xs bg-white border border-outline-variant/40 rounded-lg"
                    />
                    <span className="text-xs text-on-surface-variant">giây</span>
                  </div>
                  <div className="flex items-center gap-1.5 flex-1">
                    <span className="text-xs text-on-surface-variant">Tối đa:</span>
                    <input
                      type="number"
                      value={settings.pipeline.action_delay_max}
                      onChange={(e) =>
                        setSettings({
                          ...settings,
                          pipeline: {
                            ...settings.pipeline,
                            action_delay_max: Number(e.target.value),
                          },
                        })
                      }
                      className="w-20 px-2.5 py-1 text-xs bg-white border border-outline-variant/40 rounded-lg"
                    />
                    <span className="text-xs text-on-surface-variant">giây</span>
                  </div>
                </div>
                <span className="text-[11px] text-on-surface-variant">
                  Mô phỏng hành vi người dùng thật để chống phát hiện bot.
                </span>
              </div>
            </div>
          )}

          {/* TAB 2: REVIEW */}
          {activeTab === 'review' && (
            <div className="bg-white rounded-xl p-6 border border-outline-variant/30 shadow-xs flex flex-col gap-5">
              <div className="flex items-center gap-2 pb-3 border-b border-outline-variant/20">
                <span className="material-symbols-outlined text-primary text-[20px]">
                  fact_check
                </span>
                <h3 className="text-base font-bold text-on-surface">Quy chuẩn kiểm duyệt & Nhắc nhở</h3>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-bold text-on-surface">
                    Nhắc duyệt ý tưởng sau (giờ)
                  </label>
                  <input
                    type="number"
                    value={settings.review.summary_remind_hours}
                    onChange={(e) =>
                      setSettings({
                        ...settings,
                        review: {
                          ...settings.review,
                          summary_remind_hours: Number(e.target.value),
                        },
                      })
                    }
                    className="px-3 py-2 text-xs border border-outline-variant/40 rounded-lg focus:outline-none"
                  />
                  <span className="text-[11px] text-on-surface-variant">
                    Gửi tin nhắn thông báo Telegram nhắc editor.
                  </span>
                </div>

                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-bold text-on-surface">
                    Thời gian hết hạn duyệt (ngày)
                  </label>
                  <input
                    type="number"
                    value={settings.review.summary_expire_days}
                    onChange={(e) =>
                      setSettings({
                        ...settings,
                        review: {
                          ...settings.review,
                          summary_expire_days: Number(e.target.value),
                        },
                      })
                    }
                    className="px-3 py-2 text-xs border border-outline-variant/40 rounded-lg focus:outline-none"
                  />
                  <span className="text-[11px] text-on-surface-variant">
                    Ý tưởng quá hạn sẽ tự động chuyển sang mục bỏ qua.
                  </span>
                </div>

                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-bold text-on-surface">
                    Số lần từ chối liên tiếp tối đa
                  </label>
                  <input
                    type="number"
                    value={settings.review.max_reject_streak}
                    onChange={(e) =>
                      setSettings({
                        ...settings,
                        review: {
                          ...settings.review,
                          max_reject_streak: Number(e.target.value),
                        },
                      })
                    }
                    className="px-3 py-2 text-xs border border-outline-variant/40 rounded-lg focus:outline-none"
                  />
                  <span className="text-[11px] text-on-surface-variant">
                    Mặc định: 3 lần liên tiếp thì tạm dừng tự sinh.
                  </span>
                </div>

                <div className="flex flex-col gap-1.5">
                  <label className="text-xs font-bold text-on-surface">
                    Số lượt tạo lại video tối đa
                  </label>
                  <input
                    type="number"
                    value={settings.review.max_video_regen}
                    onChange={(e) =>
                      setSettings({
                        ...settings,
                        review: {
                          ...settings.review,
                          max_video_regen: Number(e.target.value),
                        },
                      })
                    }
                    className="px-3 py-2 text-xs border border-outline-variant/40 rounded-lg focus:outline-none"
                  />
                  <span className="text-[11px] text-on-surface-variant">
                    Vượt quá sẽ chuyển sang trạng thái từ chối kết thúc.
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* TAB 3: CONNECTIONS */}
          {activeTab === 'connection' && (
            <div className="flex flex-col gap-5">
              {/* Muse AI Cookie Dropzone */}
              <div className="bg-white rounded-xl p-6 border border-outline-variant/30 shadow-xs flex flex-col gap-4">
                <div className="flex items-center justify-between pb-3 border-b border-outline-variant/20">
                  <div className="flex items-center gap-2">
                    <span className="material-symbols-outlined text-primary text-[20px]">
                      cookie
                    </span>
                    <h3 className="text-base font-bold text-on-surface">Phiên làm việc Muse AI</h3>
                  </div>
                  <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold">
                    Kiểm tra khi chạy worker
                  </span>
                </div>

                <p className="text-xs text-on-surface-variant">
                  Hiệu lực cookie: Tải tệp JSON cookie mới xuất từ tiện ích trình duyệt để gia hạn tự động.
                </p>

                {/* Dropzone */}
                <div
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={handleCookieDrop}
                  className="border-2 border-dashed border-outline-variant/60 rounded-xl p-8 text-center flex flex-col items-center justify-center gap-2 hover:bg-surface-container-low/40 cursor-pointer transition-colors"
                >
                  <span className="material-symbols-outlined text-[36px] text-primary">
                    cloud_upload
                  </span>
                  <span className="text-xs font-bold text-on-surface">
                    Kéo thả tệp cookie JSON vào đây hoặc bấm để chọn tệp
                  </span>
                  <span className="text-[11px] text-on-surface-variant">
                    Chọn JSON cookie xuất từ trang Muse AI đã đăng nhập hoặc Playwright storage state.
                  </span>
                  <input
                    type="file"
                    accept=".json"
                    className="hidden"
                    id="cookie-file"
                    onChange={handleCookieFileInput}
                  />
                  <label
                    htmlFor="cookie-file"
                    className="mt-2 px-3 py-1.5 rounded-lg bg-surface-container-low border border-outline-variant/40 text-xs font-semibold text-primary hover:bg-surface-container cursor-pointer"
                  >
                    {uploadCookieMutation.isPending ? 'Đang nạp file...' : 'Chọn file từ máy'}
                  </label>
                </div>
              </div>

              {/* Gemini API Test */}
              <div className="bg-white rounded-xl p-5 border border-outline-variant/30 shadow-xs flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-primary-fixed flex items-center justify-center text-primary">
                    <span className="material-symbols-outlined text-[20px]">smart_toy</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-sm font-bold text-on-surface">Gemini API (Google AI)</span>
                    <span className="text-[11px] text-on-surface-variant">
                      Khóa API được nạp từ biến môi trường GEMINI_API_KEY
                    </span>
                  </div>
                </div>
                <button
                  onClick={handleTestGemini}
                  disabled={testMutation.isPending}
                  className="px-3.5 py-1.5 rounded-lg border border-outline-variant/40 bg-white text-xs font-semibold text-on-surface hover:bg-surface-container transition-colors shadow-xs"
                >
                  Thử kết nối
                </button>
              </div>

              {/* Telegram Bot Test */}
              <div className="bg-white rounded-xl p-5 border border-outline-variant/30 shadow-xs flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-blue-100 flex items-center justify-center text-blue-700">
                      <span className="material-symbols-outlined text-[20px]">send</span>
                    </div>
                    <div className="flex flex-col">
                      <span className="text-sm font-bold text-on-surface">Telegram Bot thông báo</span>
                      <span className="text-[11px] text-on-surface-variant">
                        Nhận cảnh báo duyệt video, lỗi hết cookie, sự cố pipeline
                      </span>
                    </div>
                  </div>
                  <button
                    onClick={handleTestTelegram}
                    disabled={testMutation.isPending}
                    className="px-3.5 py-1.5 rounded-lg border border-outline-variant/40 bg-white text-xs font-semibold text-on-surface hover:bg-surface-container transition-colors shadow-xs"
                  >
                    Gửi tin thử
                  </button>
                </div>

                <div className="flex items-center gap-2 pt-2 border-t border-outline-variant/20">
                  <label className="text-xs text-on-surface-variant font-medium whitespace-nowrap">
                    Chat ID đích:
                  </label>
                  <input
                    type="text"
                    value={settings.telegram_chat_id || ''}
                    onChange={(e) =>
                      setSettings({ ...settings, telegram_chat_id: e.target.value })
                    }
                    placeholder="VD: 123456789"
                    className="flex-1 px-3 py-1.5 text-xs border border-outline-variant/40 rounded-lg focus:outline-none"
                  />
                </div>
              </div>
            </div>
          )}

          {/* TAB 4: STORAGE */}
          {activeTab === 'storage' && (
            <div className="bg-white rounded-xl p-6 border border-outline-variant/30 shadow-xs flex flex-col gap-5">
              <div className="flex items-center gap-2 pb-3 border-b border-outline-variant/20">
                <span className="material-symbols-outlined text-primary text-[20px]">
                  inventory_2
                </span>
                <h3 className="text-base font-bold text-on-surface">Lưu trữ video & Tự động dọn dẹp</h3>
              </div>

              {/* Disk usage bar */}
              <div className="p-4 rounded-xl bg-surface-container-low flex flex-col gap-2.5">
                <div className="flex items-center justify-between text-xs font-bold text-on-surface">
                  <span>Dung lượng thư mục data/videos/</span>
                  <span>{settings.storage.video_folder_size_mb} MB / {settings.storage.max_storage_mb} MB</span>
                </div>
                <div className="w-full bg-surface-container-highest rounded-full h-2.5 overflow-hidden">
                  <div
                    className="bg-primary h-full rounded-full"
                    style={{
                      width: `${Math.min(100, Math.round((settings.storage.video_folder_size_mb / (settings.storage.max_storage_mb || 1)) * 100))}%`,
                    }}
                  />
                </div>
                <span className="text-[11px] text-on-surface-variant">
                  Tự động dọn dẹp an toàn các video đã xuất bản thành công.
                </span>
              </div>

              {/* Auto cleanup days */}
              <div className="flex items-center justify-between p-4 rounded-xl border border-outline-variant/30">
                <div className="flex flex-col">
                  <span className="text-xs font-bold text-on-surface">
                    Tự động xóa video cũ sau (ngày)
                  </span>
                  <span className="text-[11px] text-on-surface-variant">
                    Chỉ áp dụng với các video đã xuất bản thành công lên Reels.
                  </span>
                </div>
                <input
                  type="number"
                  value={settings.storage.auto_cleanup_days}
                  onChange={(e) =>
                    setSettings({
                      ...settings,
                      storage: {
                        ...settings.storage,
                        auto_cleanup_days: Number(e.target.value),
                      },
                    })
                  }
                  className="w-20 px-3 py-1.5 text-xs border border-outline-variant/40 rounded-lg text-center"
                />
              </div>

              {/* Cleanup button */}
              <div className="flex items-center justify-between pt-2">
                <span className="text-xs text-on-surface-variant">
                  Xóa ngay các file video tạm đã xuất bản thành công để giải phóng bộ nhớ.
                </span>
                <button
                  onClick={handleCleanup}
                  disabled={cleanupMutation.isPending}
                  className="px-4 py-2 rounded-xl bg-rose-50 text-error border border-rose-200 text-xs font-bold hover:bg-rose-100 transition-colors shadow-xs disabled:opacity-60"
                >
                  {cleanupMutation.isPending ? 'Đang dọn...' : 'Dọn ngay'}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Sticky Bottom Bar */}
      {activeTab !== 'schedule' && <div className="fixed bottom-0 left-64 right-0 bg-white/95 backdrop-blur-md border-t border-outline-variant/30 py-3.5 px-8 flex items-center justify-end gap-3 z-30 shadow-lg">
        <button
          onClick={() => {
            if (serverSettings) setSettings(serverSettings);
          }}
          className="px-4 py-2 rounded-xl border border-outline-variant/40 bg-white text-xs font-semibold text-on-surface hover:bg-surface-container transition-colors"
        >
          Hủy bỏ
        </button>

        <button
          onClick={handleSaveAll}
          disabled={updateMutation.isPending}
          className="flex items-center gap-2 px-6 py-2 rounded-xl bg-primary text-white text-xs font-bold hover:bg-primary-hover shadow-sm transition-all disabled:opacity-60"
        >
          <span className="material-symbols-outlined text-[18px]">save</span>
          <span>{updateMutation.isPending ? 'Đang lưu...' : 'Lưu cài đặt'}</span>
        </button>
      </div>}
    </div>
  );
};
