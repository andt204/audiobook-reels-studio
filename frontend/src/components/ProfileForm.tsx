import React, { useState, useEffect } from 'react';
import { Profile } from '../api/types';

import {
  ALL_PLACEHOLDERS,
  REQUIRED_PLACEHOLDERS,
  OPTIONAL_PLACEHOLDERS,
  validatePromptPlaceholders,
} from '../lib/placeholders';

interface ProfileFormProps {
  profile: Profile | null;
  isSubmitting?: boolean;
  onSave: (saved: Partial<Profile>) => void;
  onDuplicate?: (id: number) => void;
  onDelete?: (id: number) => void;
  onResume?: (id: number) => void;
  onCancel: () => void;
}

export const ProfileForm: React.FC<ProfileFormProps> = ({
  profile,
  isSubmitting = false,
  onSave,
  onDuplicate,
  onDelete,
  onResume,
  onCancel,
}) => {
  const [facebookPage, setFacebookPage] = useState(profile?.facebook_page_target || '');
  const [name, setName] = useState(profile?.name || '');
  const [chuDeCoDinh, setChuDeCoDinh] = useState(profile?.chu_de_co_dinh || '');
  const [boiCanh, setBoiCanh] = useState(profile?.boi_canh || '');
  const [giongVan, setGiongVan] = useState(
    profile?.giong_van || 'Trầm ấm, chiêm nghiệm, thuyết phục và truyền cảm hứng'
  );
  const [promptMau, setPromptMau] = useState(profile?.prompt_mau || '');
  const [tuKhoa, setTuKhoa] = useState<string[]>(profile?.tu_khoa || []);
  const [newKeyword, setNewKeyword] = useState('');
  const [soTuMin, setSoTuMin] = useState(profile?.so_tu_min || 12);
  const [soTuMax, setSoTuMax] = useState(profile?.so_tu_max || 15);
  const [hanMucNgay, setHanMucNgay] = useState(profile?.han_muc_ngay || 5);
  const [active, setActive] = useState(profile?.active ?? true);

  useEffect(() => {
    if (profile) {
      setName(profile.name);
      setFacebookPage(profile.facebook_page_target || '');
      setChuDeCoDinh(profile.chu_de_co_dinh);
      setBoiCanh(profile.boi_canh);
      setGiongVan(profile.giong_van);
      setPromptMau(profile.prompt_mau);
      setTuKhoa(profile.tu_khoa || []);
      setSoTuMin(profile.so_tu_min);
      setSoTuMax(profile.so_tu_max);
      setHanMucNgay(profile.han_muc_ngay);
      setActive(profile.active);
    }
  }, [profile]);

  // Check missing placeholders in prompt template
  const placeholderCheck = validatePromptPlaceholders(promptMau);

  const insertPlaceholder = (token: string) => {
    if (!promptMau.includes(token)) {
      setPromptMau((prev) => (prev ? `${prev} ${token}` : token));
    }
  };

  const addKeyword = () => {
    const k = newKeyword.trim().replace(/^#/, '');
    if (k && !tuKhoa.includes(k)) {
      setTuKhoa([...tuKhoa, k]);
      setNewKeyword('');
    }
  };

  const removeKeyword = (idx: number) => {
    setTuKhoa(tuKhoa.filter((_, i) => i !== idx));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave({
      name,
      facebook_page_target: facebookPage.trim(),      chu_de_co_dinh: chuDeCoDinh,
      boi_canh: boiCanh,
      giong_van: giongVan,
      prompt_mau: promptMau,
      tu_khoa: tuKhoa,
      so_tu_min: Number(soTuMin),
      so_tu_max: Number(soTuMax),
      han_muc_ngay: Number(hanMucNgay),
      active,
    });
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-white rounded-xl p-6 border border-outline-variant/30 shadow-sm flex flex-col gap-5"
    >
      {/* Header */}
      <div className="flex items-center justify-between pb-4 border-b border-outline-variant/20">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-primary-fixed flex items-center justify-center text-primary">
            <span className="material-symbols-outlined text-[20px]">badge</span>
          </div>
          <div className="flex flex-col">
            <h3 className="text-base font-bold text-on-surface">
              {profile ? `Chỉnh sửa hồ sơ: ${profile.name}` : 'Tạo hồ sơ kênh mới'}
            </h3>
            <span className="text-xs text-on-surface-variant">
              Chuẩn hoá tông giọng, bối cảnh visual và quy chuẩn sinh script
            </span>
          </div>
        </div>

        {profile && onDuplicate && (
          <button
            type="button"
            onClick={() => onDuplicate(profile.id)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-outline-variant/40 bg-surface-container-low text-xs font-semibold text-on-surface hover:bg-surface-container transition-colors"
          >
            <span className="material-symbols-outlined text-[16px]">content_copy</span>
            <span>Sao chép hồ sơ</span>
          </button>
        )}
      </div>

      {profile?.is_paused && (
        <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-300 text-amber-900 text-xs flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-[20px] text-amber-600">warning</span>
            <span>
              Hồ sơ này đang bị <strong>tạm dừng tự sinh</strong> do tích lũy {profile.reject_streak} lần từ chối kịch bản liên tiếp.
            </span>
          </div>
          {onResume && (
            <button
              type="button"
              onClick={() => onResume(profile.id)}
              className="px-3 py-1.5 rounded-lg bg-amber-600 text-white text-xs font-bold hover:bg-amber-700 transition-colors flex items-center gap-1 shrink-0"
            >
              <span className="material-symbols-outlined text-[16px]">play_arrow</span>
              <span>Tiếp tục chạy</span>
            </button>
          )}
        </div>
      )}

      {/* 1. Tên hồ sơ */}
      <div className="flex flex-col gap-1.5">
        <label className="text-xs font-bold text-on-surface">1. Tên hồ sơ kênh</label>
        <input
          type="text"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="VD: Tủ Sách Tri Thức (Kênh chính)"
          className="w-full px-3 py-2 text-sm border border-outline-variant/40 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30"
        />
      </div>

      <div className="flex flex-col gap-1.5">
        <label className="text-xs font-bold text-on-surface">Trang Facebook nhận Reels</label>
        <input type="text" value={facebookPage} onChange={(e) => setFacebookPage(e.target.value)}
          placeholder="Sách Nói - Bạn Nghe (hoặc URL/Page ID)"
          className="w-full px-3 py-2 text-sm border border-outline-variant/40 rounded-lg" />
        <p className="text-[11px] text-on-surface-variant">Muse sẽ đăng video đã duyệt lên đúng trang này; nếu trùng tên phải hỏi lại.</p>
      </div>

      {/* 2. Chủ đề kênh cố định */}
      <div className="flex flex-col gap-1.5">
        <label className="text-xs font-bold text-on-surface">2. Chủ đề kênh cố định</label>
        <input
          type="text"
          required
          value={chuDeCoDinh}
          onChange={(e) => setChuDeCoDinh(e.target.value)}
          placeholder="VD: Sách kinh điển, phát triển bản thân, tư duy tối giản..."
          className="w-full px-3 py-2 text-sm border border-outline-variant/40 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30"
        />
      </div>

      {/* 3. Bối cảnh & Visual Style */}
      <div className="flex flex-col gap-1.5">
        <label className="text-xs font-bold text-on-surface">
          3. Bối cảnh và phong cách hình ảnh cố định (Visual Style)
        </label>
        <textarea
          rows={3}
          required
          value={boiCanh}
          onChange={(e) => setBoiCanh(e.target.value)}
          placeholder="Mô tả bối cảnh hình ảnh 9:16 tối giản, ánh sáng, màu sắc..."
          className="w-full px-3 py-2 text-xs border border-outline-variant/40 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30 leading-relaxed resize-none"
        />
      </div>

      {/* 4. Giọng văn */}
      <div className="flex flex-col gap-1.5">
        <label className="text-xs font-bold text-on-surface">4. Giọng văn (Tone & Voice)</label>
        <select
          value={giongVan}
          onChange={(e) => setGiongVan(e.target.value)}
          className="w-full px-3 py-2 text-xs border border-outline-variant/40 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30 bg-white"
        >
          <option value="Trầm ấm, chiêm nghiệm, thuyết phục và truyền cảm hứng">
            Trầm ấm, chiêm nghiệm, thuyết phục và truyền cảm hứng
          </option>
          <option value="Khoa học, sắc bén, kích thích tò mò">
            Khoa học, sắc bén, kích thích tò mò
          </option>
          <option value="Mạnh mẽ, quyết đoán, thực tế">Mạnh mẽ, quyết đoán, thực tế</option>
          <option value="Nhẹ nhàng, thư giãn, chữa lành">Nhẹ nhàng, thư giãn, chữa lành</option>
        </select>
      </div>

      {/* 5. Prompt mẫu */}
      <div className="flex flex-col gap-1.5">
        <div className="flex items-center justify-between">
          <label className="text-xs font-bold text-on-surface">
            5. Prompt mẫu hoàn chỉnh (System Prompt Templates)
          </label>
          <span className="text-[11px] text-on-surface-variant font-medium">
            Click token để chèn vào kịch bản:
          </span>
        </div>

        {/* Tokens bar */}
        <div className="flex flex-wrap gap-1.5 p-2 bg-surface-container-low/60 rounded-lg border border-outline-variant/20">
          <span className="text-[10px] uppercase font-bold text-on-surface-variant self-center mr-1">
            Bắt buộc:
          </span>
          {REQUIRED_PLACEHOLDERS.map((token) => {
            const isUsed = promptMau.includes(token);
            return (
              <button
                key={token}
                type="button"
                onClick={() => insertPlaceholder(token)}
                className={`px-2 py-0.5 rounded text-[11px] font-mono transition-colors flex items-center gap-1 ${
                  isUsed
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    : 'bg-rose-50 text-rose-700 border border-rose-200 hover:bg-rose-100'
                }`}
                title={isUsed ? 'Đã có trong prompt' : 'Click để chèn token bắt buộc này'}
              >
                <span>{token}</span>
                <span className="text-[10px]">{isUsed ? '✓' : '+'}</span>
              </button>
            );
          })}
        </div>

        <textarea
          rows={6}
          required
          value={promptMau}
          onChange={(e) => setPromptMau(e.target.value)}
          placeholder="Viết kịch bản mẫu chứa các placeholder {topic}, {message}, {outline}, {closing_line}..."
          className="w-full p-3 font-mono text-xs border border-outline-variant/40 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30 leading-relaxed bg-surface-container-low/40"
        />

        {placeholderCheck.missingRequired.length > 0 && (
          <div className="text-[11px] text-error font-medium flex items-center gap-1">
            <span className="material-symbols-outlined text-[14px]">warning</span>
            <span>Thiếu placeholder bắt buộc: {placeholderCheck.missingRequired.join(', ')}</span>
          </div>
        )}

        {placeholderCheck.unrecognizedTokens.length > 0 && (
          <div className="text-[11px] text-amber-600 font-medium flex items-center gap-1">
            <span className="material-symbols-outlined text-[14px]">help_outline</span>
            <span>Token không chuẩn: {placeholderCheck.unrecognizedTokens.join(', ')}</span>
          </div>
        )}
      </div>

      {/* 6. Từ khóa ưu tiên */}
      <div className="flex flex-col gap-1.5">
        <label className="text-xs font-bold text-on-surface">
          6. Từ khóa ưu tiên (Hashtags & Keywords)
        </label>
        <div className="flex flex-wrap gap-1.5 items-center">
          {tuKhoa.map((k, idx) => (
            <span
              key={idx}
              className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-surface-container-high text-xs font-medium text-on-surface"
            >
              <span>#{k}</span>
              <button
                type="button"
                onClick={() => removeKeyword(idx)}
                className="hover:text-error"
              >
                <span className="material-symbols-outlined text-[13px]">close</span>
              </button>
            </span>
          ))}
          <div className="flex items-center gap-1 border border-outline-variant/40 rounded-full px-2 py-0.5">
            <input
              type="text"
              placeholder="+ Thêm từ khóa..."
              value={newKeyword}
              onChange={(e) => setNewKeyword(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  addKeyword();
                }
              }}
              className="text-xs bg-transparent border-0 focus:outline-none w-24"
            />
            <button
              type="button"
              onClick={addKeyword}
              className="text-primary hover:text-primary-hover"
            >
              <span className="material-symbols-outlined text-[15px]">add</span>
            </button>
          </div>
        </div>
      </div>

      {/* 7. Giới hạn số từ & Hạn mức */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 p-3 bg-surface-container-low/50 rounded-xl border border-outline-variant/20">
        <div className="flex flex-col gap-1">
          <label className="text-[11px] font-semibold text-on-surface-variant">
            Số từ tối thiểu (mỗi đoạn 5s)
          </label>
          <input
            type="number"
            value={soTuMin}
            onChange={(e) => setSoTuMin(Number(e.target.value))}
            className="px-2.5 py-1.5 text-xs bg-white border border-outline-variant/40 rounded-lg focus:outline-none"
          />
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-[11px] font-semibold text-on-surface-variant">
            Số từ tối đa (mỗi đoạn 5s)
          </label>
          <input
            type="number"
            value={soTuMax}
            onChange={(e) => setSoTuMax(Number(e.target.value))}
            className="px-2.5 py-1.5 text-xs bg-white border border-outline-variant/40 rounded-lg focus:outline-none"
          />
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-[11px] font-semibold text-on-surface-variant">
            Hạn mức Reels / ngày
          </label>
          <input
            type="number"
            value={hanMucNgay}
            onChange={(e) => setHanMucNgay(Number(e.target.value))}
            className="px-2.5 py-1.5 text-xs bg-white border border-outline-variant/40 rounded-lg focus:outline-none"
          />
        </div>
      </div>

      {/* Active toggle */}
      <div className="flex items-center justify-between p-3 rounded-xl border border-outline-variant/30 bg-white">
        <div className="flex flex-col">
          <span className="text-xs font-bold text-on-surface">Kích hoạt hồ sơ</span>
          <span className="text-[11px] text-on-surface-variant">
            Cho phép AI tự động chọn hồ sơ này để sinh video
          </span>
        </div>
        <input
          type="checkbox"
          checked={active}
          onChange={(e) => setActive(e.target.checked)}
          className="h-5 w-5 text-primary rounded border-outline-variant/40 focus:ring-primary cursor-pointer"
        />
      </div>

      {/* Footer Buttons */}
      <div className="flex items-center justify-between pt-3 border-t border-outline-variant/20">
        <div>
          {profile && onDelete && (
            <button
              type="button"
              onClick={() => {
                if (window.confirm(`Bạn có chắc chắn muốn xóa hồ sơ "${profile.name}"?`)) {
                  onDelete(profile.id);
                }
              }}
              className="px-3 py-2 rounded-lg border border-error/30 text-error text-xs font-semibold hover:bg-error/10 transition-colors flex items-center gap-1"
            >
              <span className="material-symbols-outlined text-[16px]">delete</span>
              <span>Xóa hồ sơ</span>
            </button>
          )}
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onCancel}
            className="px-4 py-2 rounded-lg border border-outline-variant/40 text-on-surface-variant text-xs font-semibold hover:bg-surface-container transition-colors"
          >
            Hủy bỏ
          </button>
          <button
            type="submit"
            disabled={!placeholderCheck.isValid || isSubmitting}
            className="flex items-center gap-1.5 px-5 py-2 rounded-lg bg-primary text-white text-xs font-bold hover:bg-primary-hover shadow-sm disabled:opacity-50 transition-colors"
          >
            <span className="material-symbols-outlined text-[16px]">save</span>
            <span>{isSubmitting ? 'Đang lưu...' : 'Lưu hồ sơ'}</span>
          </button>
        </div>
      </div>
    </form>
  );
};
