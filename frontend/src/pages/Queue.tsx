import React, { useState } from 'react';
import { QueueTable } from '../components/QueueTable';
import { JobDrawer } from '../components/JobDrawer';
import { useSelectedProfile } from '../hooks/useSelectedProfile';
import { useStatus } from '../api/hooks/useStatus';
import {
  useJobs,
  useRetryJob,
  useConfirmJob,
  useRunNow,
  useDeleteQueue,
  useTogglePipeline,
} from '../api/hooks/useJobs';
import { JobItem } from '../api/types';
import { showToast } from '../hooks/useToast';

export const Queue: React.FC = () => {
  const { selectedProfileId } = useSelectedProfile();
  const { data: statusData } = useStatus(
    selectedProfileId === 'all' ? undefined : selectedProfileId
  );
  const isPipelinePaused = statusData?.pipeline_paused || false;

  const [selectedJob, setSelectedJob] = useState<JobItem | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');

  const { data: jobsData, isLoading } = useJobs({
    profileId: selectedProfileId === 'all' ? undefined : selectedProfileId,
    status: statusFilter === 'all' ? undefined : statusFilter,
    q: searchQuery || undefined,
    page: 1,
    pageSize: 50,
  });

  const jobs = jobsData?.items || [];
  const retryMutation = useRetryJob();
  const confirmMutation = useConfirmJob();
  const runNowMutation = useRunNow();
  const deleteQueue = useDeleteQueue();
  const handleDeleteJob = (id: number) => {
    if (window.confirm(`Xóa tác vụ #${id} khỏi hàng đợi?`)) deleteQueue.mutate({ id }, { onSuccess: () => setSelectedJob(null) });
  };
  const handleClearQueue = () => {
    if (window.confirm('Xóa toàn bộ job chờ tạo và lỗi tạo video của hồ sơ đang chọn? Giữ lại job đang chạy, video chờ duyệt và bài đăng.')) {
      deleteQueue.mutate({ profileId: selectedProfileId === 'all' ? undefined : selectedProfileId }, { onSuccess: () => setSelectedJob(null) });
    }
  };
  const togglePipelineMutation = useTogglePipeline();

  const statusTabs = [
    { key: 'all', label: 'Tất cả', count: jobsData?.total ?? jobs.length },
    { key: 'cho_tao', label: 'Chờ tạo' },
    { key: 'dang_tao', label: 'Đang tạo' },
    { key: 'cho_duyet_video', label: 'Chờ duyệt' },
    { key: 'da_duyet', label: 'Đã duyệt' },
    { key: 'cho_xep_lich', label: 'Chờ xếp lịch' },
    { key: 'da_len_lich', label: 'Muse đã nhận lịch' },
    { key: 'huy_chua_ro', label: 'Hủy chưa rõ' },
    { key: 'cho_dang', label: 'Chờ đăng' },
    { key: 'da_dang', label: 'Đã đăng' },
    { key: 'loi', label: 'Lỗi' },
    { key: 'dang_chua_ro', label: 'Đăng chưa rõ' },
  ];

  const handleRetryJob = (id: number) => {
    retryMutation.mutate(id, {
      onSuccess: () => {
        setSelectedJob(null);
        if (!isPipelinePaused) runNowMutation.mutate();
      },
    });
  };

  const handleConfirmPosted = (id: number) => {
    confirmMutation.mutate(
      { id, payload: { result: 'posted' } },
      { onSuccess: () => setSelectedJob(null) }
    );
  };

  const handleRetryPublish = (id: number) => {
    confirmMutation.mutate(
      { id, payload: { result: 'retry_publish' } },
      { onSuccess: () => setSelectedJob(null) }
    );
  };

  const handleRunNow = () => {
    runNowMutation.mutate();
  };

  return (
    <div className="p-6 md:p-8 flex flex-col gap-6 max-w-[1600px] mx-auto w-full relative">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex flex-col">
          <div className="flex items-center gap-2 text-xs">
            <span className="h-2 w-2 rounded-full bg-primary" />
            <span className="text-[11px] font-bold uppercase tracking-wider text-on-surface-variant">
              TỰ ĐỘNG HOÁ LUỒNG PHÁT HÀNH
            </span>
          </div>
          <div className="flex items-center gap-3 mt-1">
            <h1 className="text-2xl font-bold text-on-surface tracking-tight">
              Hàng đợi xử lý tác vụ Reels
            </h1>
            <span className="px-2.5 py-0.5 rounded-full bg-surface-container-high text-xs font-bold text-on-surface">
              {jobsData?.total ?? jobs.length} tác vụ trong hệ thống
            </span>
          </div>
        </div>

        {/* Action buttons */}
        <div className="flex flex-wrap items-center gap-3">
          <button onClick={handleClearQueue} disabled={deleteQueue.isPending} className="px-3.5 py-2 rounded-xl text-xs font-semibold border border-rose-200 text-error disabled:opacity-50">
            {deleteQueue.isPending ? 'Đang xóa...' : 'Xóa queue chờ/lỗi'}
          </button>
          <button
            onClick={() => togglePipelineMutation.mutate(!isPipelinePaused)}
            disabled={togglePipelineMutation.isPending}
            className={`flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors shadow-xs ${
              isPipelinePaused
                ? 'bg-amber-50 text-amber-800 border-amber-300'
                : 'bg-white text-on-surface border-outline-variant/40 hover:bg-surface-container'
            }`}
          >
            <span className="material-symbols-outlined text-[18px]">
              {isPipelinePaused ? 'play_arrow' : 'pause_circle'}
            </span>
            <span>{isPipelinePaused ? 'Tiếp tục Pipeline' : 'Tạm dừng Pipeline'}</span>
          </button>

          <button
            onClick={handleRunNow}
            disabled={runNowMutation.isPending}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-primary text-white text-xs font-bold hover:bg-primary-hover shadow-sm transition-colors disabled:opacity-60"
          >
            <span className={`material-symbols-outlined text-[18px] ${runNowMutation.isPending ? 'animate-spin' : ''}`}>
              play_circle
            </span>
            <span>{runNowMutation.isPending ? 'Đang gửi...' : 'Chạy ngay (Run Now)'}</span>
          </button>
        </div>
      </div>

      {/* Filter Tabs & Search */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-outline-variant/20">
        {/* Status Pills */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-2 md:pb-0 scrollbar-none">
          {statusTabs.map((tab) => {
            const isActive = statusFilter === tab.key;
            return (
              <button
                key={tab.key}
                onClick={() => setStatusFilter(tab.key)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
                  isActive
                    ? 'bg-primary text-white shadow-xs'
                    : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container'
                }`}
              >
                <span>{tab.label}</span>
                {tab.count !== undefined && (
                  <span
                    className={`px-1.5 py-0.2 rounded-full text-[10px] font-bold ${
                      isActive ? 'bg-white/20 text-white' : 'bg-surface-container-high text-on-surface'
                    }`}
                  >
                    {tab.count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Search */}
        <div className="relative">
          <span className="material-symbols-outlined absolute left-3 top-2.5 text-[18px] text-on-surface-variant">
            search
          </span>
          <input
            type="text"
            placeholder="Tìm theo chủ đề, mã ID (#REEL)..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-9 pr-3 py-1.5 text-xs bg-white border border-outline-variant/40 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 w-72"
          />
        </div>
      </div>

      {/* Loading state */}
      {isLoading && jobs.length === 0 && (
        <div className="p-12 text-center text-xs text-on-surface-variant">
          Đang tải dữ liệu hàng đợi tác vụ...
        </div>
      )}

      {/* Queue Table */}
      <div className="bg-white rounded-xl border border-outline-variant/30 shadow-xs overflow-hidden">
        <QueueTable
          jobs={jobs}
          onSelectJob={(j) => setSelectedJob(j)}
          onDelete={handleDeleteJob}
          deleting={deleteQueue.isPending}
          onRetry={(id) => handleRetryJob(id)}
          onConfirmPosted={(id) => handleConfirmPosted(id)}
        />
      </div>

      {/* Drawer */}
      {selectedJob && (
        <>
          <div
            onClick={() => setSelectedJob(null)}
            className="fixed inset-0 bg-black/40 z-40 backdrop-blur-xs transition-opacity animate-in fade-in"
          />
          <JobDrawer
            job={selectedJob}
            onClose={() => setSelectedJob(null)}
            onRetry={(id) => handleRetryJob(id)}
            retrying={retryMutation.isPending}
            onConfirmPosted={(id) => handleConfirmPosted(id)}
            onRetryPublish={(id) => handleRetryPublish(id)}
            onUploadCookie={() => {
              showToast('Vui lòng vào tab Cài đặt để cập nhật Cookie mới.', 'info');
              setSelectedJob(null);
            }}
          />
        </>
      )}
    </div>
  );
};
