import React, { useRef, useState } from 'react';

interface VideoPlayerProps {
  videoUrl?: string;
  durationSec: number;
  resolution: string;
  fps: number;
  fileSizeMb: number;
  onTimeUpdate?: (currentTime: number) => void;
}

export const VideoPlayer: React.FC<VideoPlayerProps> = ({
  videoUrl,
  durationSec,
  resolution,
  fps,
  fileSizeMb,
  onTimeUpdate,
}) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);

  const togglePlay = () => {
    if (!videoRef.current) return;
    if (isPlaying) {
      videoRef.current.pause();
      setIsPlaying(false);
    } else {
      videoRef.current.play();
      setIsPlaying(true);
    }
  };

  const handleTimeUpdate = () => {
    if (!videoRef.current) return;
    const time = videoRef.current.currentTime;
    setCurrentTime(time);
    if (onTimeUpdate) {
      onTimeUpdate(time);
    }
  };

  const formatProgress = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
  };

  return (
    <div className="flex flex-col gap-3">
      {/* 9:16 Video Frame */}
      <div className="relative aspect-[9/16] w-full max-w-[340px] mx-auto bg-black rounded-2xl overflow-hidden shadow-xl border border-outline-variant/30 flex items-center justify-center group">
        {videoUrl ? (
          <video
            ref={videoRef}
            src={videoUrl}
            className="w-full h-full object-cover"
            loop
            onTimeUpdate={handleTimeUpdate}
            onClick={togglePlay}
          />
        ) : (
          <div className="flex flex-col items-center justify-center p-6 text-center text-white/70">
            <span className="material-symbols-outlined text-[48px] text-white/30 mb-2">
              videocam_off
            </span>
            <span className="text-sm">Video đang được render</span>
          </div>
        )}

        {/* Top left channel badge */}
        <div className="absolute top-3 left-3 flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-black/60 backdrop-blur-md text-white text-xs z-10">
          <span className="material-symbols-outlined text-[14px]">auto_stories</span>
          <span className="font-medium text-[11px]">Tủ Sách Tri Thức</span>
        </div>

        {/* Top right time badge */}
        <div className="absolute top-3 right-3 px-2 py-0.5 rounded-md bg-black/70 backdrop-blur-md text-white font-mono text-xs z-10">
          {formatProgress(currentTime)} / {formatProgress(durationSec)}
        </div>

        {/* Center play button on pause or hover */}
        {(!isPlaying || !videoUrl) && (
          <button
            onClick={togglePlay}
            className="absolute inset-0 m-auto w-14 h-14 rounded-full bg-primary/90 text-white flex items-center justify-center shadow-lg hover:scale-110 transition-transform z-20"
          >
            <span className="material-symbols-outlined text-[32px] ml-1">play_arrow</span>
          </button>
        )}

        {/* Bottom controls overlay */}
        <div className="absolute bottom-0 inset-x-0 p-3 bg-gradient-to-t from-black/80 via-black/40 to-transparent flex flex-col gap-1.5 opacity-90 group-hover:opacity-100 transition-opacity z-10">
          {/* Progress bar */}
          <div
            className="w-full h-1.5 bg-white/30 rounded-full overflow-hidden cursor-pointer"
            onClick={(e) => {
              if (!videoRef.current) return;
              const rect = e.currentTarget.getBoundingClientRect();
              const pos = (e.clientX - rect.left) / rect.width;
              videoRef.current.currentTime = pos * durationSec;
            }}
          >
            <div
              className="bg-primary h-full transition-all"
              style={{ width: `${(currentTime / durationSec) * 100}%` }}
            />
          </div>

          <div className="flex items-center justify-between text-white/90 text-xs">
            <button onClick={togglePlay} className="hover:text-white">
              <span className="material-symbols-outlined text-[20px]">
                {isPlaying ? 'pause' : 'play_arrow'}
              </span>
            </button>
            <span className="font-mono text-[11px]">
              {formatProgress(currentTime)} / {formatProgress(durationSec)}
            </span>
          </div>
        </div>
      </div>

      {/* ffprobe Specs */}
      <div className="grid grid-cols-3 gap-2 text-center text-xs p-3 rounded-xl bg-surface-container-low border border-outline-variant/30">
        <div className="flex flex-col">
          <span className="text-[10px] text-on-surface-variant font-medium">Độ phân giải</span>
          <span className="font-semibold text-on-surface">{resolution}</span>
        </div>
        <div className="flex flex-col border-x border-outline-variant/30">
          <span className="text-[10px] text-on-surface-variant font-medium">Tốc độ khung hình</span>
          <span className="font-semibold text-on-surface">{fps} FPS</span>
        </div>
        <div className="flex flex-col">
          <span className="text-[10px] text-on-surface-variant font-medium">Dung lượng file</span>
          <span className="font-semibold text-on-surface">{fileSizeMb} MB MP4</span>
        </div>
      </div>
    </div>
  );
};
