import React from 'react';
import { useNavigate } from 'react-router-dom';
import { StatCard } from '../components/StatCard';
import { PipelineStrip } from '../components/PipelineStrip';
import { ActivityList } from '../components/ActivityList';
import { ServiceCards } from '../components/ServiceCards';
import { useSelectedProfile } from '../hooks/useSelectedProfile';
import { useDashboard, useSyncDashboard } from '../api/hooks/useDashboard';

export const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const { selectedProfile } = useSelectedProfile();
  const { data, isLoading } = useDashboard();
  const syncMutation = useSyncDashboard();

  if (isLoading && !data) {
    return (
      <div className="p-12 text-center text-xs text-on-surface-variant">
        Đang tải thông số tổng quan hệ thống...
      </div>
    );
  }

  const stats = data?.stats || {
    ideas_pending: 0,
    videos_pending: 0,
    posted_today: 0,
    daily_limit: 0,
    errors_count: 0,
  };

  const pipeline = data?.pipeline || {
    phase1_ideas: 0,
    phase2_rendering: 0,
    phase3_video_review: 0,
    phase4_posted: 0,
  };

  const activity = data?.activity || [];
  const services = data?.services || {
    storage_used_gb: 0,
    storage_total_gb: 100.0,
    video_count: 0,
    gemini_status: 'Hoạt động',
    muse_worker_status: 'Sẵn sàng',
    publisher_status: 'Trực tuyến',
    cookie_status: 'Còn hạn',
    cookie_remaining_hours: 24.0,
  };

  return (
    <div className="p-6 md:p-8 flex flex-col gap-6 max-w-[1600px] mx-auto w-full">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-col">
          <div className="flex items-center gap-2 text-on-surface-variant text-xs font-semibold">
            <span>Kênh hoạt động</span>
            <span>•</span>
            <span className="text-primary font-bold">
              {selectedProfile ? selectedProfile.name : 'Tất cả các kênh'}
            </span>
            <span className="inline-flex items-center px-2 py-0.5 rounded-full bg-secondary-container text-on-secondary-container text-[11px] font-bold">
              {selectedProfile?.active ?? true ? 'Tự động hoá Bật' : 'Chờ kích hoạt'}
            </span>
          </div>
          <h1 className="text-2xl md:text-3xl font-bold text-on-surface tracking-tight mt-1">
            Tổng quan hệ thống
          </h1>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => syncMutation.mutate()}
            disabled={syncMutation.isPending}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-outline-variant/40 hover:bg-surface-container text-on-surface text-xs font-semibold transition-colors shadow-xs disabled:opacity-60"
          >
            <span className={`material-symbols-outlined text-[18px] ${syncMutation.isPending ? 'animate-spin text-primary' : ''}`}>
              sync
            </span>
            <span>{syncMutation.isPending ? 'Đang đồng bộ...' : 'Đồng bộ ngay'}</span>
          </button>
        </div>
      </div>

      {/* 4 Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Ý tưởng chờ duyệt"
          value={stats.ideas_pending}
          unit="nội dung"
          icon="lightbulb"
          colorScheme="primary"
          bottomActionText="Xử lý [I]"
          onBottomAction={() => navigate('/ideas')}
        />

        <StatCard
          title="Video chờ duyệt"
          value={stats.videos_pending}
          unit="Reels (9:16)"
          icon="slideshow"
          colorScheme="amber"
          bottomActionText="Xem ngay [V]"
          onBottomAction={() => navigate('/video-review')}
        />

        <StatCard
          title="Đã đăng hôm nay"
          value={`${stats.posted_today}/${stats.daily_limit}`}
          unit="Reels"
          icon="publish"
          colorScheme="secondary"
          progressPercent={Math.min(100, Math.round((stats.posted_today / (stats.daily_limit || 1)) * 100))}
          subtitle={`Theo lịch đã áp dụng: ${stats.daily_limit} reels/ngày`}
        />

        <StatCard
          title="Lỗi cần xử lý"
          value={stats.errors_count}
          unit="sự cố phát hiện"
          icon="warning"
          colorScheme="rose"
          bottomActionText="Sửa ngay [Q]"
          onBottomAction={() => navigate('/queue')}
        />
      </div>

      {/* Pipeline Status Strip */}
      <PipelineStrip
        phase1={pipeline.phase1_ideas}
        phase2={pipeline.phase2_rendering}
        phase3={pipeline.phase3_video_review}
        phase4={pipeline.phase4_posted}
      />

      {/* Split Section: Activity & Services */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Recent Activities (2 cols on large screen) */}
        <div className="lg:col-span-2">
          <ActivityList activities={activity} />
        </div>

        {/* Right column: Services + Quick Action */}
        <div className="flex flex-col gap-5">
          <ServiceCards
            storageUsed={services.storage_used_gb}
            storageTotal={services.storage_total_gb}
            videoCount={services.video_count}
            geminiStatus={services.gemini_status}
            museWorkerStatus={services.muse_worker_status}
            publisherStatus={services.publisher_status}
            cookieStatus={services.cookie_status}
            cookieHours={services.cookie_remaining_hours}
            onRenewCookie={() => navigate('/settings')}
          />

          {/* Quick Action Card */}
          <div className="p-5 rounded-2xl bg-gradient-to-br from-primary to-indigo-800 text-white shadow-md flex flex-col gap-3">
            <span className="text-[11px] font-bold uppercase tracking-wider text-indigo-200">
              HÀNH ĐỘNG NHANH
            </span>
            <div className="flex flex-col">
              <h3 className="text-lg font-bold">
                {stats.videos_pending > 0
                  ? `Duyệt ${stats.videos_pending} video reels đang chờ`
                  : 'Kiểm tra kịch bản ý tưởng mới'}
              </h3>
              <p className="text-xs text-indigo-100 mt-1 leading-relaxed">
                Các video đã được AI tổng hợp xong phần phụ đề và hình ảnh nền 9:16.
              </p>
            </div>
            <button
              onClick={() => navigate(stats.videos_pending > 0 ? '/video-review' : '/ideas')}
              className="mt-2 w-full py-2.5 px-4 rounded-xl bg-white text-primary text-xs font-bold hover:bg-indigo-50 shadow-sm transition-all flex items-center justify-center gap-2"
            >
              <span>{stats.videos_pending > 0 ? 'Chuyển đến màn duyệt [V]' : 'Duyệt ý tưởng [I]'}</span>
              <span className="material-symbols-outlined text-[18px]">play_circle</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
