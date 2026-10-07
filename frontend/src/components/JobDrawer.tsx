import React from 'react';
import { JobItem, VideoStatus } from '../api/types';
import { StatusBadge } from './StatusBadge';
import { useJobDetail } from '../api/hooks/useJobs';
import { PublishScheduleControls } from './PublishScheduleControls';

interface JobDrawerProps {
  job: JobItem | null;
  onClose: () => void;
  onRetry: (id: number) => void;
  retrying?: boolean;
  onUploadCookie: () => void;
  onConfirmPosted: (id: number) => void;
  onRetryPublish?: (id: number) => void;
}

export const JobDrawer: React.FC<JobDrawerProps> = ({
  job,
  onClose,
  onRetry,
  retrying = false,
  onUploadCookie,
  onConfirmPosted,
  onRetryPublish,
}) => {
  const { data: jobDetail } = useJobDetail(job?.id || null);

  if (!job) return null;

  const activeJob = jobDetail || job;
  const isCookieError = ['COOKIE_HET_HAN','cookie_het_han'].includes(activeJob.error_code || '');
  const isGeminiWaiting=activeJob.status==='cho_tao' && activeJob.error_code==='gemini_tam_thoi';
  const canRetryRender=!activeJob.post_id && (activeJob.status==='loi' || isGeminiWaiting);
  const isUnclear = activeJob.status === 'dang_chua_ro' && activeJob.schedule_owner !== 'scheduled_muse';
  const isPublishError = activeJob.post_id && activeJob.status === 'loi' && activeJob.schedule_owner !== 'scheduled_muse';

  return (
    <div className="fixed inset-y-0 right-0 w-full max-w-[480px] bg-white shadow-2xl z-50 flex flex-col border-l border-outline-variant/30 animate-in slide-in-from-right duration-200">
      {/* Drawer Header */}
      <div className="p-4 border-b border-outline-variant/20 flex items-center justify-between bg-surface-container-low/50">
        <div className="flex flex-col">
          <span className="text-[11px] font-bold uppercase tracking-wider text-on-surface-variant">
            NGĂN KÉO THANH TRA TÁC VỤ
          </span>
          <h3 className="text-base font-bold text-on-surface flex items-center gap-2">
            <span>{activeJob.task_code}</span>
            <span>-</span>
            <span className="truncate max-w-[240px]">{activeJob.topic}</span>
          </h3>
        </div>
        <button
          onClick={onClose}
          className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-colors"
        >
          <span className="material-symbols-outlined text-[20px]">close</span>
        </button>
      </div>

      {/* Drawer Body */}
      <div className="flex-1 overflow-y-auto p-5 flex flex-col gap-4">
        {/* Status Pill */}
        <div className="flex items-center justify-between p-3 rounded-xl bg-surface-container-low border border-outline-variant/20">
          <span className="text-xs font-semibold text-on-surface">Trạng thái hiện tại:</span>
          <StatusBadge status={activeJob.status as VideoStatus} type="video" />
        </div>

        {/* Error Notification if expired */}
        {(activeJob.status === 'loi' || isGeminiWaiting) && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 flex flex-col gap-2">
            <div className="flex items-center gap-2 text-rose-800 font-bold text-xs">
              <span className="material-symbols-outlined text-[18px] text-error">
                cookie_off
              </span>
              <span>{activeJob.error_code || 'Lỗi hệ thống'}</span>
            </div>
            <p className="text-xs text-rose-700 leading-relaxed">
              {activeJob.error_description || 'Đã xảy ra sự cố trong quá trình xử lý tự động.'}
            </p>
          </div>
        )}

        {activeJob.platform_post_url && (
          <a href={activeJob.platform_post_url} target="_blank" rel="noopener noreferrer" className="text-sm text-primary underline">
            Mở bài Reels để kiểm tra trên Facebook
          </a>
        )}

        <PublishScheduleControls job={activeJob}/>
        {/* System Logs */}
        <div className="flex flex-col gap-1.5 flex-1">
          <div className="flex items-center justify-between text-xs font-semibold text-on-surface">
            <span>Nhật ký xử lý hệ thống (Logs)</span>
            <button
              onClick={() => navigator.clipboard.writeText((activeJob.logs || []).join('\n'))}
              className="flex items-center gap-1 text-[11px] text-primary hover:underline"
            >
              <span className="material-symbols-outlined text-[13px]">content_copy</span>
              <span>Sao chép</span>
            </button>
          </div>
          <div className="p-3 rounded-xl bg-slate-900 text-slate-200 font-mono text-[11px] leading-relaxed flex flex-col gap-1 overflow-y-auto max-h-48 border border-slate-800">
            {(activeJob.logs && activeJob.logs.length > 0
              ? activeJob.logs
              : [
                  '[INFO] Tác vụ đã được khởi tạo trong hàng đợi.',
                  '[INFO] Đang chờ tiến trình worker tiếp nhận xử lý.',
                ]
            ).map((log, idx) => (
              <span key={idx} className="whitespace-pre-wrap">
                {log}
              </span>
            ))}
          </div>
        </div>

        {/* Profile Info Card */}
        <div className="p-3 rounded-xl bg-surface-container-low/70 border border-outline-variant/20 flex items-center justify-between text-xs">
          <span className="text-on-surface-variant">Hồ sơ kênh:</span>
          <span className="font-semibold text-on-surface">{activeJob.profile_name}</span>
        </div>
      </div>

      {/* Drawer Footer Actions */}
      <div className="p-4 border-t border-outline-variant/20 bg-surface-container-low/40 flex flex-col gap-2">
        {isCookieError && (
          <button
            onClick={onUploadCookie}
            className="w-full py-2.5 px-4 rounded-xl bg-primary text-white text-xs font-bold hover:bg-primary-hover shadow-sm transition-colors flex items-center justify-center gap-2"
          >
            <span className="material-symbols-outlined text-[16px]">upload_file</span>
            <span>Cập nhật Cookie mới</span>
          </button>
        )}

        {(isUnclear || isPublishError) && (
          <div className="flex flex-col gap-2">
            <button
              onClick={() => onConfirmPosted(activeJob.post_id || activeJob.id)}
              className="w-full py-2.5 px-4 rounded-xl bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-700 shadow-sm transition-colors flex items-center justify-center gap-2"
            >
              <span className="material-symbols-outlined text-[16px]">task_alt</span>
              <span>Xác nhận: Đã đăng thành công lên Reels</span>
            </button>

            {onRetryPublish && (
              <button
                onClick={() => onRetryPublish(activeJob.post_id || activeJob.id)}
                className="w-full py-2 px-3 rounded-xl border border-emerald-300 bg-emerald-50 text-emerald-800 text-xs font-semibold hover:bg-emerald-100 transition-colors flex items-center justify-center gap-1.5"
              >
                <span className="material-symbols-outlined text-[16px]">publish</span>
                <span>Thử xuất bản lại (giữ nguyên video)</span>
              </button>
            )}
          </div>
        )}

        <button
          onClick={() => onRetry(activeJob.id)}
          disabled={!canRetryRender || retrying}
          className="w-full py-2.5 px-4 rounded-xl border border-outline-variant/50 bg-white text-on-surface text-xs font-bold hover:bg-surface-container transition-colors flex items-center justify-center gap-2"
        >
          <span className="material-symbols-outlined text-[16px]">replay</span>
          <span>{retrying ? 'Đang yêu cầu thử lại...' : 'Thử lại render video'}</span>
        </button>
      </div>
    </div>
  );
};
