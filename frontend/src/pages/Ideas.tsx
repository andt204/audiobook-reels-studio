import React, { useState } from 'react';
import { IdeaCard } from '../components/IdeaCard';
import { Banner } from '../components/Banner';
import { EmptyState } from '../components/EmptyState';
import { useSelectedProfile } from '../hooks/useSelectedProfile';
import {
  useIdeas,
  useApproveIdea,
  useRejectIdea,
  useUpdateIdea,
  useGenerateIdea,
  useResumeIdeas,
} from '../api/hooks/useIdeas';
import { Idea } from '../api/types';
import { useHotkeys } from '../hooks/useHotkeys';
import { showToast } from '../hooks/useToast';

export const Ideas: React.FC = () => {
  const { selectedProfileId, selectedProfile } = useSelectedProfile();
  const [searchQuery, setSearchQuery] = useState('');

  const { data: ideasData, isLoading } = useIdeas({
    profileId: selectedProfileId === 'all' ? undefined : selectedProfileId,
    status: 'cho_duyet',
    page: 1,
    pageSize: 50,
  });

  const ideas = ideasData?.items || [];
  const approveMutation = useApproveIdea();
  const rejectMutation = useRejectIdea();
  const updateMutation = useUpdateIdea();
  const generateMutation = useGenerateIdea();
  const resumeMutation = useResumeIdeas();

  // Filter ideas by search & status
  const pendingIdeas = ideas.filter(
    (i) =>
      i.status === 'cho_duyet' &&
      (i.chu_de.toLowerCase().includes(searchQuery.toLowerCase()) ||
        i.the_loai.toLowerCase().includes(searchQuery.toLowerCase()) ||
        i.thong_diep.toLowerCase().includes(searchQuery.toLowerCase()))
  );

  const activeIdea = pendingIdeas[0];

  const handleApprove = (id: number) => {
    approveMutation.mutate({ id });
    showToast(`Đã duyệt kịch bản #${id} và chuyển sang hàng đợi tạo video!`, 'success');
  };

  const handleReject = (id: number, reason?: string) => {
    rejectMutation.mutate({ id, reason });
  };

  const handleSaveEdit = (id: number, updatedData: Partial<Idea>) => {
    updateMutation.mutate({ id, data: updatedData });
  };

  const handleGenerateNew = () => {
    const profId = selectedProfileId === 'all' ? (selectedProfile?.id || 1) : selectedProfileId;
    generateMutation.mutate({ profile_id: profId });
  };

  // Keyboard Shortcuts: 'a' -> Approve first idea, 'r' -> Reject first idea
  useHotkeys({
    a: () => {
      if (activeIdea) handleApprove(activeIdea.id);
    },
    r: () => {
      if (activeIdea) handleReject(activeIdea.id);
    },
  });

  return (
    <div className="p-6 md:p-8 flex flex-col gap-6 max-w-[1200px] mx-auto w-full">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-primary-fixed flex items-center justify-center text-primary shadow-xs">
            <span className="material-symbols-outlined text-[24px]">lightbulb</span>
          </div>
          <div className="flex flex-col">
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold text-on-surface tracking-tight">
                Duyệt ý tưởng Reels
              </h1>
              <span className="px-2.5 py-0.5 rounded-full bg-primary-fixed/40 text-primary text-xs font-bold">
                {pendingIdeas.length} ý tưởng đang chờ
              </span>
            </div>
            <p className="text-xs text-on-surface-variant">
              Kiểm duyệt các kịch bản tóm tắt sách AI tự động đề xuất trước khi render video
            </p>
          </div>
        </div>

        {/* Search & Generate */}
        <div className="flex items-center gap-2.5">
          <div className="relative">
            <span className="material-symbols-outlined absolute left-3 top-2.5 text-[18px] text-on-surface-variant">
              search
            </span>
            <input
              type="text"
              placeholder="Ví dụ: Tâm lý học, Đắc nhân tâm..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-9 pr-3 py-2 text-xs bg-white border border-outline-variant/40 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 w-60"
            />
          </div>

          <button
            onClick={handleGenerateNew}
            disabled={generateMutation.isPending}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-primary text-white text-xs font-bold hover:bg-primary-hover shadow-sm transition-colors disabled:opacity-60"
          >
            <span className={`material-symbols-outlined text-[18px] ${generateMutation.isPending ? 'animate-spin' : ''}`}>
              auto_awesome
            </span>
            <span>{generateMutation.isPending ? 'Đang sinh...' : 'Sinh ý tưởng mới'}</span>
          </button>
        </div>
      </div>

      {/* Paused Banner if current profile is paused */}
      {selectedProfile?.is_paused && (
        <Banner
          type="warning"
          title="Hồ sơ kênh đang tạm dừng tự sinh:"
          message={`Hồ sơ "${selectedProfile.name}" đã đạt chuỗi từ chối liên tiếp (${selectedProfile.reject_streak} lần). Hệ thống tạm dừng tự sinh kịch bản để tránh lãng phí token.`}
          actionText="Bỏ tạm dừng"
          onAction={() => {
            resumeMutation.mutate(selectedProfile.id);
          }}
        />
      )}

      {/* Loading indicator */}
      {isLoading && pendingIdeas.length === 0 && (
        <div className="p-12 text-center text-xs text-on-surface-variant">
          Đang tải danh sách ý tưởng kịch bản...
        </div>
      )}

      {/* Ideas List */}
      {!isLoading && pendingIdeas.length === 0 ? (
        <EmptyState
          icon="check_circle"
          title="Đã duyệt hết tất cả ý tưởng!"
          description="Hiện không còn kịch bản nào đang chờ duyệt. Bạn có thể bấm 'Sinh ý tưởng mới' để Gemini phân tích và trích xuất thêm ý tưởng từ sách."
          actionText="Sinh ý tưởng mới bằng Gemini"
          onAction={handleGenerateNew}
        />
      ) : (
        <div className="flex flex-col gap-6">
          {pendingIdeas.map((idea) => (
            <IdeaCard
              key={idea.id}
              idea={idea}
              onApprove={handleApprove}
              onReject={handleReject}
              onSaveEdit={handleSaveEdit}
            />
          ))}
        </div>
      )}
    </div>
  );
};
