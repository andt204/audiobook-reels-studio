import React, { useState, useEffect } from 'react';
import { Idea } from '../api/types';

interface IdeaCardProps {
  idea: Idea;
  onApprove: (id: number) => void;
  onReject: (id: number, reason?: string) => void;
  onSaveEdit: (id: number, updatedIdea: Partial<Idea>) => void;
}

export const IdeaCard: React.FC<IdeaCardProps> = ({
  idea,
  onApprove,
  onReject,
  onSaveEdit,
}) => {
  const [isEditing, setIsEditing] = useState(false);
  const [showRejectInput, setShowRejectInput] = useState(false);
  const [rejectReason, setRejectReason] = useState('');

  // Editable states
  const draftKey = `draft_idea_${idea.id}`;
  const [title, setTitle] = useState(idea.chu_de);
  const [message, setMessage] = useState(idea.thong_diep);
  const [scenes, setScenes] = useState<string[]>(idea.dien_bien);
  const [closingLine, setClosingLine] = useState(idea.cau_chot);

  // Restore draft if exists
  useEffect(() => {
    const saved = localStorage.getItem(draftKey);
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        setTitle(parsed.title || idea.chu_de);
        setMessage(parsed.message || idea.thong_diep);
        setScenes(parsed.scenes || idea.dien_bien);
        setClosingLine(parsed.closingLine || idea.cau_chot);
      } catch {}
    }
  }, [idea.id]);

  // Auto-save draft to localStorage
  const handleFieldChange = (
    newTitle = title,
    newMessage = message,
    newScenes = scenes,
    newClosing = closingLine
  ) => {
    localStorage.setItem(
      draftKey,
      JSON.stringify({
        title: newTitle,
        message: newMessage,
        scenes: newScenes,
        closingLine: newClosing,
      })
    );
  };

  const handleSave = () => {
    onSaveEdit(idea.id, {
      chu_de: title,
      thong_diep: message,
      dien_bien: scenes,
      cau_chot: closingLine,
    });
    localStorage.removeItem(draftKey);
    setIsEditing(false);
  };

  const handleCancelEdit = () => {
    localStorage.removeItem(draftKey);
    setTitle(idea.chu_de);
    setMessage(idea.thong_diep);
    setScenes(idea.dien_bien);
    setClosingLine(idea.cau_chot);
    setIsEditing(false);
  };

  const handleConfirmReject = () => {
    onReject(idea.id, rejectReason.trim() || undefined);
    setShowRejectInput(false);
    setRejectReason('');
  };

  if (isEditing) {
    return (
      <div className="bg-white rounded-xl p-6 border-2 border-primary/40 shadow-md flex flex-col gap-4">
        <div className="flex items-center justify-between pb-3 border-b border-outline-variant/30">
          <div className="flex items-center gap-2 text-primary font-semibold text-sm">
            <span className="material-symbols-outlined text-[18px]">edit_note</span>
            <span>Chế độ chỉnh sửa trực tiếp — Thay đổi các thông điệp trước khi render</span>
          </div>
          <span className="text-xs text-on-surface-variant italic">Bản nháp tự lưu vào máy</span>
        </div>

        {/* Tiêu đề */}
        <div className="flex flex-col gap-1.5">
          <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">
            Tiêu đề chủ đề Reels
          </label>
          <input
            type="text"
            value={title}
            onChange={(e) => {
              setTitle(e.target.value);
              handleFieldChange(e.target.value, message, scenes, closingLine);
            }}
            className="w-full px-3 py-2 text-base font-semibold border border-outline-variant/50 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30"
          />
        </div>

        {/* Thông điệp cốt lõi */}
        <div className="flex flex-col gap-1.5">
          <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">
            Thông điệp cốt lõi
          </label>
          <textarea
            value={message}
            rows={2}
            onChange={(e) => {
              setMessage(e.target.value);
              handleFieldChange(title, e.target.value, scenes, closingLine);
            }}
            className="w-full px-3 py-2 text-sm border border-outline-variant/50 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30 resize-none"
          />
        </div>

        {/* 4 Phân cảnh */}
        <div className="flex flex-col gap-2">
          <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">
            4 Phân cảnh mô phỏng video (20 giây)
          </label>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {scenes.map((scene, idx) => (
              <div key={idx} className="flex gap-2 p-2.5 bg-surface-container-low rounded-lg border border-outline-variant/20">
                <span className="flex-shrink-0 w-6 h-6 rounded-md bg-primary text-white font-bold text-xs flex items-center justify-center">
                  {idx + 1}
                </span>
                <textarea
                  value={scene}
                  rows={4}
                  onChange={(e) => {
                    const updated = [...scenes];
                    updated[idx] = e.target.value;
                    setScenes(updated);
                    handleFieldChange(title, message, updated, closingLine);
                  }}
                  className="w-full text-xs bg-transparent border-0 focus:outline-none resize-y leading-relaxed"
                />
              </div>
            ))}
          </div>
        </div>

        {/* Câu kết tâm đắc */}
        <div className="flex flex-col gap-1.5">
          <label className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">
            Câu kết tâm đắc (Quote chốt)
          </label>
          <input
            type="text"
            value={closingLine}
            onChange={(e) => {
              setClosingLine(e.target.value);
              handleFieldChange(title, message, scenes, e.target.value);
            }}
            className="w-full px-3 py-2 text-sm border border-outline-variant/50 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30 italic"
          />
        </div>

        {/* Action buttons */}
        <div className="flex items-center justify-end gap-2 pt-2 border-t border-outline-variant/20">
          <button
            onClick={handleCancelEdit}
            className="px-4 py-2 rounded-lg border border-outline-variant/40 text-on-surface-variant text-sm font-semibold hover:bg-surface-container transition-colors"
          >
            Hủy sửa
          </button>
          <button
            onClick={handleSave}
            className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-primary text-white text-sm font-semibold hover:bg-primary-hover shadow-sm transition-colors"
          >
            <span className="material-symbols-outlined text-[18px]">save</span>
            <span>Lưu thay đổi</span>
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl p-6 border border-outline-variant/30 shadow-sm flex flex-col gap-4 hover:shadow-md transition-shadow">
      {/* Top badges */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex items-center gap-2">
          <span className="px-2.5 py-0.5 rounded-full bg-primary-fixed/40 text-primary font-bold tracking-wider uppercase text-[11px]">
            {idea.the_loai}
          </span>
          <span className="text-on-surface-variant flex items-center gap-1">
            <span className="material-symbols-outlined text-[15px]">schedule</span>
            20 giây (9:16)
          </span>
          {idea.sach_tham_khao && (
            <span className="text-on-surface-variant flex items-center gap-1">
              <span className="material-symbols-outlined text-[15px]">menu_book</span>
              {idea.sach_tham_khao}
              <span className="text-[10px] text-on-surface-variant/60 italic ml-1">
                (AI gợi ý)
              </span>
            </span>
          )}
        </div>
      </div>

      {/* Title */}
      <h3 className="text-xl font-bold text-on-surface tracking-tight leading-snug">
        {idea.chu_de}
      </h3>

      {/* Core message */}
      <p className="text-sm text-on-surface-variant leading-relaxed">
        <strong className="text-on-surface font-semibold mr-1">Thông điệp cốt lõi:</strong>
        {idea.thong_diep}
      </p>

      {/* 4 Numbered Scene Boxes */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 my-1">
        {idea.dien_bien.map((scene, idx) => (
          <div
            key={idx}
            className="flex flex-col gap-1.5 p-3.5 rounded-xl bg-surface-container-low/70 border border-outline-variant/30 hover:bg-surface-container-low transition-colors h-full"
          >
            <div className="flex items-center justify-between pb-1.5 border-b border-outline-variant/15">
              <span className="px-2 py-0.5 rounded-md bg-primary-fixed text-primary font-bold text-[11px]">
                Cảnh {idx + 1}
              </span>
              <span className="text-[11px] text-on-surface-variant/70 font-mono font-medium">
                {idx * 5}s - {(idx + 1) * 5}s
              </span>
            </div>
            <p className="text-xs text-on-surface leading-relaxed mt-1 whitespace-pre-wrap break-words">
              {scene}
            </p>
          </div>
        ))}
      </div>

      {/* Closing Quote */}
      <div className="p-3.5 rounded-xl bg-primary-fixed/20 border-l-4 border-primary flex items-start gap-3">
        <span className="material-symbols-outlined text-primary text-[24px] flex-shrink-0">
          format_quote
        </span>
        <div className="flex flex-col">
          <span className="text-[11px] font-bold uppercase tracking-wider text-primary">
            CÂU KẾT TÂM ĐẮC
          </span>
          <p className="text-sm font-medium text-on-surface italic mt-0.5">
            "{idea.cau_chot}"
          </p>
        </div>
      </div>

      {/* Inline Reject Reason Drawer */}
      {showRejectInput && (
        <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex flex-col gap-2">
          <span className="text-xs font-semibold text-rose-900">
            Lý do từ chối (giúp Gemini rút kinh nghiệm cho lần sinh sau):
          </span>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="VD: Chủ đề quá trừu tượng, lời thoại khó hiểu..."
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              className="flex-1 px-3 py-1.5 text-xs bg-white border border-rose-300 rounded-lg focus:outline-none"
            />
            <button
              onClick={handleConfirmReject}
              className="px-3 py-1.5 bg-error text-white text-xs font-semibold rounded-lg hover:bg-rose-700 transition-colors"
            >
              Xác nhận từ chối
            </button>
            <button
              onClick={() => setShowRejectInput(false)}
              className="px-3 py-1.5 bg-white text-on-surface-variant text-xs font-medium rounded-lg border border-outline-variant/30"
            >
              Hủy
            </button>
          </div>
        </div>
      )}

      {/* Bottom Actions */}
      <div className="flex items-center justify-end pt-3 border-t border-outline-variant/20">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowRejectInput(!showRejectInput)}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg border border-rose-200 bg-rose-50 text-error text-xs font-semibold hover:bg-rose-100 transition-colors"
          >
            <span className="material-symbols-outlined text-[16px]">close</span>
            <span>Từ chối</span>
            <span className="opacity-70 text-[10px] font-mono">[R]</span>
          </button>

          <button
            onClick={() => setIsEditing(true)}
            className="flex items-center gap-1 px-3 py-1.5 rounded-lg border border-outline-variant/40 bg-white text-on-surface text-xs font-semibold hover:bg-surface-container transition-colors"
          >
            <span className="material-symbols-outlined text-[16px]">edit</span>
            <span>Sửa</span>
          </button>

          <button
            onClick={() => onApprove(idea.id)}
            className="flex items-center gap-1 px-4 py-1.5 rounded-lg bg-primary text-white text-xs font-semibold hover:bg-primary-hover shadow-sm transition-colors"
          >
            <span className="material-symbols-outlined text-[16px]">check</span>
            <span>Duyệt</span>
            <span className="opacity-80 text-[10px] font-mono">[A]</span>
          </button>
        </div>
      </div>
    </div>
  );
};
