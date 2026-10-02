import React, { useState, useEffect } from 'react';
import { ProfileForm } from '../components/ProfileForm';
import { useSelectedProfile } from '../hooks/useSelectedProfile';
import {
  useProfiles,
  useCreateProfile,
  useUpdateProfile,
  useDuplicateProfile,
  useResumeProfile,
  useDeleteProfile,
} from '../api/hooks/useProfiles';
import { Profile } from '../api/types';
import { showToast } from '../hooks/useToast';

export const Profiles: React.FC = () => {
  const { selectedProfileId, setSelectedProfileId } = useSelectedProfile();
  const { data: profiles = [], isLoading } = useProfiles();

  const createMutation = useCreateProfile();
  const updateMutation = useUpdateProfile();
  const duplicateMutation = useDuplicateProfile();
  const resumeMutation = useResumeProfile();
  const deleteMutation = useDeleteProfile();

  const [activeEditingId, setActiveEditingId] = useState<number | 'new'>(
    selectedProfileId === 'all' ? 1 : selectedProfileId
  );

  // Sync activeEditingId when profiles load or change
  useEffect(() => {
    if (activeEditingId !== 'new' && profiles.length > 0) {
      const exists = profiles.some((p) => p.id === activeEditingId);
      if (!exists) {
        setActiveEditingId(profiles[0].id);
      }
    }
  }, [profiles, activeEditingId]);

  const currentEditingProfile =
    activeEditingId === 'new'
      ? null
      : profiles.find((p) => p.id === activeEditingId) || null;

  const handleSaveProfile = (savedData: Partial<Profile>) => {
    if (activeEditingId === 'new') {
      createMutation.mutate(savedData, {
        onSuccess: (newProfile) => {
          setActiveEditingId(newProfile.id);
          setSelectedProfileId(newProfile.id);
          showToast(`Đã tạo mới hồ sơ kênh "${newProfile.name}"!`, 'success');
        },
        onError: (err) => {
          showToast(err.message || 'Không thể tạo hồ sơ', 'error');
        },
      });
    } else {
      updateMutation.mutate(
        { id: activeEditingId, data: savedData },
        {
          onSuccess: (updated) => {
            showToast(`Đã cập nhật hồ sơ "${updated.name}" thành công!`, 'success');
          },
          onError: (err) => {
            showToast(err.message || 'Không thể cập nhật hồ sơ', 'error');
          },
        }
      );
    }
  };

  const handleDuplicate = (id: number) => {
    duplicateMutation.mutate(id, {
      onSuccess: (duplicated) => {
        setActiveEditingId(duplicated.id);
        setSelectedProfileId(duplicated.id);
        showToast(`Đã nhân bản hồ sơ "${duplicated.name}"!`, 'info');
      },
      onError: (err) => {
        showToast(err.message || 'Không thể nhân bản hồ sơ', 'error');
      },
    });
  };

  const handleResume = (id: number) => {
    resumeMutation.mutate(id, {
      onSuccess: () => {
        showToast('Đã tiếp tục hoạt động cho hồ sơ kênh!', 'success');
      },
      onError: (err) => {
        showToast(err.message || 'Không thể mở lại hồ sơ', 'error');
      },
    });
  };

  const handleDelete = (id: number) => {
    deleteMutation.mutate(id, {
      onSuccess: () => {
        showToast('Đã xóa hồ sơ kênh thành công!', 'success');
        if (profiles.length > 1) {
          const next = profiles.find((p) => p.id !== id);
          if (next) {
            setActiveEditingId(next.id);
            setSelectedProfileId(next.id);
          }
        } else {
          setActiveEditingId('new');
        }
      },
      onError: (err) => {
        showToast(err.message || 'Không thể xóa hồ sơ kênh', 'error');
      },
    });
  };

  return (
    <div className="p-6 md:p-8 flex flex-col gap-6 max-w-[1500px] mx-auto w-full">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-outline-variant/20">
        <div className="flex flex-col">
          <div className="flex items-center gap-2 text-xs">
            <span className="material-symbols-outlined text-primary text-[18px]">
              tune
            </span>
            <span className="text-[11px] font-bold uppercase tracking-wider text-on-surface-variant">
              CẤU HÌNH AI & HỆ THỐNG SÁNG TẠO
            </span>
          </div>
          <h1 className="text-2xl font-bold text-on-surface tracking-tight mt-1">
            Quản lý Hồ sơ kênh & Thiết lập Prompt Reels
          </h1>
          <p className="text-xs text-on-surface-variant mt-0.5">
            Chuẩn hoá tông giọng, bối cảnh visual và quy chuẩn sinh script cho từng phân khúc nội dung mạng xã hội.
          </p>
        </div>

        <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-surface-container text-xs text-on-surface font-medium">
          <span className="material-symbols-outlined text-primary text-[18px]">memory</span>
          <span>Mô hình mặc định: <strong>Gemini 2.5 • Muse AI</strong></span>
        </div>
      </div>

      {/* 2-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Profile list (4 cols) */}
        <div className="lg:col-span-4 flex flex-col gap-4">
          <button
            onClick={() => setActiveEditingId('new')}
            className={`w-full py-2.5 px-4 rounded-xl border border-dashed text-xs font-bold flex items-center justify-center gap-2 transition-colors ${
              activeEditingId === 'new'
                ? 'border-primary bg-primary-fixed/20 text-primary'
                : 'border-primary/50 text-primary hover:bg-primary-fixed/20'
            }`}
          >
            <span className="material-symbols-outlined text-[18px]">add_circle</span>
            <span>Tạo hồ sơ mới</span>
          </button>

          {/* Profile Cards */}
          <div className="flex flex-col gap-3">
            {isLoading && profiles.length === 0 && (
              <div className="p-8 text-center text-xs text-on-surface-variant">
                Đang tải danh sách hồ sơ kênh...
              </div>
            )}

            {profiles.map((p) => {
              const isSelected = activeEditingId === p.id;
              return (
                <div
                  key={p.id}
                  onClick={() => {
                    setActiveEditingId(p.id);
                    setSelectedProfileId(p.id);
                  }}
                  className={`p-4 rounded-xl border cursor-pointer transition-all flex flex-col gap-2.5 ${
                    isSelected
                      ? 'border-2 border-primary bg-primary-fixed/10 shadow-sm'
                      : 'border-outline-variant/30 bg-white hover:bg-surface-container-low/60'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-lg bg-surface-container-high flex items-center justify-center text-primary">
                        <span className="material-symbols-outlined text-[18px]">
                          auto_stories
                        </span>
                      </div>
                      <span className="font-bold text-sm text-on-surface">{p.name}</span>
                    </div>

                    <div className="flex items-center gap-1.5">
                      {isSelected && (
                        <span className="material-symbols-outlined text-primary text-[20px]">
                          check_circle
                        </span>
                      )}
                    </div>
                  </div>

                  <p className="text-xs text-on-surface-variant line-clamp-2 leading-relaxed">
                    {p.chu_de_co_dinh}
                  </p>

                  <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-outline-variant/20 text-xs">
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                        p.active
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      <span className={`h-1.5 w-1.5 rounded-full ${p.active ? 'bg-emerald-500' : 'bg-slate-400'}`} />
                      {p.active ? 'Đang hoạt động' : 'Chờ kích hoạt'}
                    </span>

                    {p.is_paused && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-700 border border-amber-300">
                        <span className="material-symbols-outlined text-[13px]">pause_circle</span>
                        Tạm dừng (Streak {p.reject_streak})
                      </span>
                    )}

                    <span className="text-[11px] text-on-surface-variant flex items-center gap-0.5 ml-auto">
                      <span className="material-symbols-outlined text-[13px]">bolt</span>
                      {p.han_muc_ngay} reels/ngày
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Informational Callout */}
          <div className="p-4 rounded-xl bg-blue-50/70 border border-blue-200 text-blue-900 text-xs flex items-start gap-3 leading-relaxed">
            <span className="material-symbols-outlined text-[20px] text-blue-600 flex-shrink-0">
              info
            </span>
            <p>
              Hồ sơ kênh là kim chỉ nam giúp AI sinh nội dung đồng nhất về phong cách và hình ảnh giữa các lượt render Reels tự động.
            </p>
          </div>
        </div>

        {/* Right Column: Profile Form (8 cols) */}
        <div className="lg:col-span-8">
          <ProfileForm
            profile={currentEditingProfile}
            isSubmitting={createMutation.isPending || updateMutation.isPending}
            onSave={handleSaveProfile}
            onDuplicate={handleDuplicate}
            onResume={handleResume}
            onDelete={handleDelete}
            onCancel={() => {
              if (profiles.length > 0) setActiveEditingId(profiles[0].id);
            }}
          />
        </div>
      </div>
    </div>
  );
};
