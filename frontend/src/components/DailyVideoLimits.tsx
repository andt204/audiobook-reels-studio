import React, { useEffect, useState } from 'react';
import { useProfiles, useUpdateProfile } from '../api/hooks/useProfiles';
import type { Profile } from '../api/types';
import { showToast } from '../hooks/useToast';

const LimitRow: React.FC<{ profile: Profile }> = ({ profile }) => {
  const [value, setValue] = useState(String(profile.han_muc_ngay));
  const update = useUpdateProfile();
  useEffect(() => setValue(String(profile.han_muc_ngay)), [profile.han_muc_ngay]);
  const limit = Number(value);
  const valid = value.trim() !== '' && Number.isSafeInteger(limit) && limit >= 0;
  const changed = valid && limit !== profile.han_muc_ngay;
  return (
    <form className="flex flex-wrap items-end gap-3 rounded-lg border border-outline-variant/30 p-3"
      onSubmit={(event) => {
        event.preventDefault();
        if (!changed || update.isPending) return;
        update.mutate({ id: profile.id, data: { han_muc_ngay: limit } }, {
          onSuccess: () => showToast(`Đã lưu hạn mức ${limit} video/ngày cho ${profile.name}.`, 'success'),
          onError: (error) => showToast(error.message, 'error'),
        });
      }}>
      <div className="flex-1 min-w-0">
        <label htmlFor={`daily-video-limit-${profile.id}`} className="block text-xs font-bold text-on-surface mb-2">{profile.name}</label>
        <input id={`daily-video-limit-${profile.id}`} type="number" min="0" step="1" required
          value={value} onChange={(event) => setValue(event.target.value)} disabled={update.isPending}
          className="w-32 px-3 py-2 text-xs border border-outline-variant/40 rounded-lg" />
        <span className="ml-2 text-xs text-on-surface-variant">video/ngày</span>
        {!valid && <p className="mt-1 text-xs text-red-600">Nhập số nguyên từ 0 trở lên.</p>}
      </div>
      <button type="submit" disabled={!changed || update.isPending}
        className="px-4 py-2 rounded-lg bg-primary text-white text-xs font-semibold disabled:opacity-50">
        {update.isPending ? 'Đang lưu...' : 'Lưu hạn mức'}
      </button>
    </form>
  );
};

export const DailyVideoLimits: React.FC = () => {
  const profiles = useProfiles();
  return (
    <section className="flex flex-col gap-3 border-t border-outline-variant/20 pt-4">
      <h4 className="text-sm font-bold text-on-surface">Số video tạo tối đa mỗi ngày</h4>
      <p className="text-[11px] text-on-surface-variant">
        Hạn mức riêng cho từng hồ sơ, tính theo ngày giờ Việt Nam. Mỗi kịch bản bắt đầu tạo chiếm một suất, kể cả khi tạo lỗi.
        Đặt 0 để ngừng nhận job mới. Lưu xong, nhấn Run now để xử lý các job đang chờ; video đang chạy vẫn tiếp tục.
      </p>
      {profiles.isLoading && <p className="text-xs">Đang tải hồ sơ...</p>}
      {profiles.isError && <p className="text-xs text-red-600">Không tải được hạn mức. <button onClick={() => profiles.refetch()} className="underline">Thử lại</button></p>}
      {profiles.data?.map((profile) => <LimitRow key={profile.id} profile={profile} />)}
      {profiles.data?.length === 0 && <p className="text-xs">Tạo hồ sơ kênh để cấu hình hạn mức.</p>}
    </section>
  );
};
