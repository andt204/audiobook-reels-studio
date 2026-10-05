import React, { useState } from 'react';
import { PhanDoanItem } from '../api/types';

interface SceneAccordionProps {
  scenes: PhanDoanItem[];
  currentPlayTime?: number;
  durationSec?: number;
}

export const SceneAccordion: React.FC<SceneAccordionProps> = ({
  scenes,
  currentPlayTime = 0,
  durationSec,
}) => {
  // Planned scene timing comes from the script, not a fixed five-second split.
  const activeSceneIndex = scenes.find((scene) => {
    const match = scene.time_range.match(/^\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)/);
    return match && currentPlayTime >= Number(match[1]) && currentPlayTime < Number(match[2]);
  })?.segment_index || 0;
  const [expandedIndex, setExpandedIndex] = useState<number>(activeSceneIndex || 1);

  return (
    <div className="flex flex-col gap-2.5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-primary text-[20px]">
            view_timeline
          </span>
          <h4 className="text-sm font-bold text-on-surface">
            {scenes.length} Phân cảnh & Kịch bản lồng tiếng
          </h4>
        </div>
        <span className="text-xs text-on-surface-variant font-mono">
          {durationSec ? `Thời lượng video: ${durationSec} giây` : 'Mốc cảnh theo kịch bản'}
        </span>
      </div>

      <div className="flex flex-col gap-2">
        {scenes.map((scene) => {
          const isPlaying = activeSceneIndex === scene.segment_index;
          const isExpanded = expandedIndex === scene.segment_index;

          return (
            <div
              key={scene.segment_index}
              className={`rounded-xl border transition-all overflow-hidden ${
                isPlaying
                  ? 'border-primary ring-2 ring-primary/20 bg-primary-fixed/10'
                  : 'border-outline-variant/30 bg-white'
              }`}
            >
              {/* Header */}
              <button
                onClick={() => setExpandedIndex(isExpanded ? 0 : scene.segment_index)}
                className="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-surface-container-low/50 transition-colors"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <span
                    className={`w-6 h-6 rounded-md text-xs font-bold flex items-center justify-center flex-shrink-0 ${
                      isPlaying
                        ? 'bg-primary text-white animate-pulse'
                        : 'bg-surface-container-high text-on-surface'
                    }`}
                  >
                    {scene.segment_index}
                  </span>
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="text-xs font-bold text-on-surface">
                      Phân cảnh {scene.segment_index} ({scene.time_range})
                    </span>
                    {isPlaying && (
                      <span className="px-2 py-0.5 rounded-full bg-primary text-white text-[10px] font-semibold">
                        Đang phát
                      </span>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <span className="text-[11px] text-on-surface-variant font-mono hidden sm:inline">
                    {scene.word_count} từ
                  </span>
                  <span className="material-symbols-outlined text-[18px] text-on-surface-variant">
                    {isExpanded ? 'expand_less' : 'expand_more'}
                  </span>
                </div>
              </button>

              {/* Content */}
              {isExpanded && (
                <div className="px-4 pb-4 pt-1 flex flex-col gap-3 text-xs bg-surface-container-low/30 border-t border-outline-variant/15">
                  {/* Animation description */}
                  <div className="flex flex-col gap-1 p-2.5 rounded-lg bg-white border border-outline-variant/30">
                    <div className="flex items-center gap-1.5 font-semibold text-primary">
                      <span className="material-symbols-outlined text-[15px]">brush</span>
                      <span>Mô tả hình ảnh & animation (Muse AI):</span>
                    </div>
                    <p className="text-on-surface leading-relaxed pl-5">
                      "{scene.animation}"
                    </p>
                  </div>

                  {/* Voiceover script */}
                  <div className="flex flex-col gap-1 p-2.5 rounded-lg bg-white border border-outline-variant/30">
                    <div className="flex items-center justify-between font-semibold text-secondary">
                      <div className="flex items-center gap-1.5">
                        <span className="material-symbols-outlined text-[15px]">record_voice_over</span>
                        <span>Kịch bản lồng tiếng:</span>
                      </div>
                      <span className="text-[11px] text-on-surface-variant font-normal">
                        {scene.word_count} từ / Nhịp chuẩn (12-15 từ)
                      </span>
                    </div>
                    <p className="text-on-surface font-medium leading-relaxed pl-5">
                      "{scene.loi_thoai}"
                    </p>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
