import React from 'react';
import { JobItem, VideoStatus } from '../api/types';
import { StatusBadge } from './StatusBadge';
import { formatDateVietnamese } from '../lib/format';

interface QueueTableProps {
  jobs: JobItem[];
  selectedJobId?: number;
  onSelectJob: (job: JobItem) => void;
  onDelete?: (id: number) => void;
  deleting?: boolean;
  onRetry?: (id: number) => void;
  onConfirmPosted?: (id: number) => void;
}

export const QueueTable: React.FC<QueueTableProps> = ({
  jobs,
  selectedJobId,
  onSelectJob,
  onRetry,
  onDelete,
  deleting,
  onConfirmPosted,
}) => {
  return (
    <div className="w-full overflow-x-auto bg-white rounded-xl border border-outline-variant/30 shadow-xs">
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="border-b border-outline-variant/20 bg-surface-container-low/60 text-[11px] font-bold text-on-surface-variant uppercase tracking-wider">
            <th className="py-3 px-4">Mã tác vụ</th>
            <th className="py-3 px-4">Chủ đề & Trích đoạn</th>
            <th className="py-3 px-4">Hồ sơ kênh</th>
            <th className="py-3 px-4">Trạng thái</th>
            <th className="py-3 px-4">Cập nhật</th>
            <th className="py-3 px-4 text-right">Thao tác</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-outline-variant/15 text-xs">
          {jobs.map((job) => {
            const isSelected = selectedJobId === job.id;
            return (
              <tr
                key={job.id}
                onClick={() => onSelectJob(job)}
                className={`cursor-pointer transition-colors ${
                  isSelected
                    ? 'bg-primary-fixed/20'
                    : 'hover:bg-surface-container-low/50'
                }`}
              >
                <td className="py-3.5 px-4 font-mono font-bold text-primary">
                  {job.task_code}
                </td>
                <td className="py-3.5 px-4 max-w-xs">
                  <div className="flex flex-col">
                    <span className="font-semibold text-on-surface text-sm">
                      {job.topic}
                    </span>
                    {job.book_title && (
                      <span className="text-[11px] text-on-surface-variant truncate">
                        {job.book_title}
                      </span>
                    )}
                  </div>
                </td>
                <td className="py-3.5 px-4">
                  <div className="flex items-center gap-1.5 text-on-surface font-medium">
                    <span className="material-symbols-outlined text-[16px] text-primary">
                      auto_stories
                    </span>
                    <span>{job.profile_name}</span>
                  </div>
                </td>
                <td className="py-3.5 px-4">
                  {job.schedule_state==='canceled' ? <span className="text-xs text-on-surface-variant">Đã hủy lịch đăng</span> : <StatusBadge status={job.status as VideoStatus} type="video" />}
                  {job.status==='cho_dang' && job.scheduled_at && job.schedule_state!=='canceled' && <p className="mt-1 text-[11px] text-primary">Lịch: {new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'}).format(new Date(job.scheduled_at))} (VN)</p>}
                  {['cho_tao','dang_tao'].includes(job.status) && job.error_description && (
                    <p className="mt-1 max-w-xs text-[11px] text-amber-700">{job.error_description}{job.retry_at && <> Hẹn thử: {formatDateVietnamese(job.retry_at)}.</>}</p>
                  )}
                </td>
                <td className="py-3.5 px-4 text-on-surface-variant font-mono text-[11px]">
                  {formatDateVietnamese(job.updated_at)}
                </td>
                <td className="py-3.5 px-4 text-right">
                  {onDelete && !job.post_id && ['cho_tao', 'loi'].includes(job.status) && (
                    <button disabled={deleting} onClick={(event) => { event.stopPropagation(); onDelete(job.id); }} className="mr-3 text-error text-xs font-semibold disabled:opacity-50" aria-label={`Xóa tác vụ ${job.id}`}>Xóa</button>
                  )}
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onSelectJob(job);
                    }}
                    className="p-1.5 rounded-lg text-on-surface-variant hover:text-primary hover:bg-surface-container transition-colors"
                  >
                    <span className="material-symbols-outlined text-[18px]">
                      visibility
                    </span>
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};
