import React from 'react';

interface CaptionEditorProps {
  caption: string;
  onChange: (newCaption: string) => void;
  onSuggestAnother?: () => void;
}

export const CaptionEditor: React.FC<CaptionEditorProps> = ({
  caption,
  onChange,
  onSuggestAnother,
}) => {
  const MAX_CHARS = 2200;
  const currentLength = caption.length;

  return (
    <div className="flex flex-col gap-2 p-4 rounded-xl bg-white border border-outline-variant/30 shadow-xs">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 font-bold text-sm text-on-surface">
          <span className="material-symbols-outlined text-primary text-[18px]">notes</span>
          <span>Nội dung bài đăng (Caption Reels)</span>
        </div>

        {onSuggestAnother && (
          <button
            onClick={onSuggestAnother}
            className="flex items-center gap-1 text-xs font-semibold text-primary hover:text-primary-hover hover:underline"
          >
            <span className="material-symbols-outlined text-[15px]">auto_awesome</span>
            <span>Gợi ý caption khác bằng AI</span>
          </button>
        )}
      </div>

      <textarea
        value={caption}
        onChange={(e) => onChange(e.target.value)}
        rows={4}
        maxLength={MAX_CHARS}
        placeholder="Nhập caption cho video Reels..."
        className="w-full text-xs p-3 border border-outline-variant/40 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/30 resize-none leading-relaxed"
      />

      <div className="flex items-center justify-between text-[11px] text-on-surface-variant">
        <span>Có thể chỉnh sửa trực tiếp trước khi duyệt đăng</span>
        <span className={currentLength > MAX_CHARS ? 'text-error font-bold' : ''}>
          Đếm ký tự: {currentLength} / {MAX_CHARS.toLocaleString()}
        </span>
      </div>
    </div>
  );
};
