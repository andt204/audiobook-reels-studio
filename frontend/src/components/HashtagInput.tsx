import React, { useState } from 'react';

interface HashtagInputProps {
  hashtags: string[];
  onChange: (tags: string[]) => void;
}

export const HashtagInput: React.FC<HashtagInputProps> = ({ hashtags, onChange }) => {
  const [newTag, setNewTag] = useState('');

  const removeTag = (indexToRemove: number) => {
    onChange(hashtags.filter((_, idx) => idx !== indexToRemove));
  };

  const addTag = () => {
    const trimmed = newTag.trim().replace(/^#/, '');
    if (trimmed && !hashtags.includes(trimmed)) {
      onChange([...hashtags, trimmed]);
      setNewTag('');
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      addTag();
    }
  };

  return (
    <div className="flex flex-col gap-2 p-4 rounded-xl bg-white border border-outline-variant/30 shadow-xs">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold text-on-surface">Danh sách thẻ Hashtag đề xuất</span>
        <span className="text-[11px] text-on-surface-variant">Tối ưu thuật toán FB/IG</span>
      </div>

      <div className="flex flex-wrap gap-1.5 items-center">
        {hashtags.map((tag, idx) => (
          <span
            key={idx}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-primary-fixed/30 text-primary text-xs font-semibold border border-primary-fixed-dim/40"
          >
            <span>#{tag}</span>
            <button
              onClick={() => removeTag(idx)}
              className="hover:text-error transition-colors"
            >
              <span className="material-symbols-outlined text-[14px]">close</span>
            </button>
          </span>
        ))}

        <div className="flex items-center gap-1 border border-outline-variant/40 rounded-full px-2.5 py-0.5 bg-surface-container-low/50">
          <span className="text-xs text-on-surface-variant font-mono">#</span>
          <input
            type="text"
            placeholder="Thêm tag..."
            value={newTag}
            onChange={(e) => setNewTag(e.target.value)}
            onKeyDown={handleKeyDown}
            className="text-xs bg-transparent border-0 focus:outline-none w-20"
          />
          <button onClick={addTag} className="text-primary hover:text-primary-hover">
            <span className="material-symbols-outlined text-[16px]">add</span>
          </button>
        </div>
      </div>
    </div>
  );
};
