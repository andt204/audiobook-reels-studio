import React, { useState, useEffect } from 'react';
import { VideoPlayer } from '../components/VideoPlayer';
import { SceneAccordion } from '../components/SceneAccordion';
import { CaptionEditor } from '../components/CaptionEditor';
import { HashtagInput } from '../components/HashtagInput';
import { EmptyState } from '../components/EmptyState';
import { useSelectedProfile } from '../hooks/useSelectedProfile';
import {
  useVideos,
  useApproveVideo,
  useRejectVideo,
} from '../api/hooks/useVideos';
import { apiClient } from '../api/client';
import { CaptionSuggestResponse } from '../api/types';
import { useHotkeys } from '../hooks/useHotkeys';
import { showToast } from '../hooks/useToast';

export const VideoReview: React.FC = () => {
  const { selectedProfileId } = useSelectedProfile();
  const [currentIndex, setCurrentIndex] = useState(0);
  const [playbackTime, setPlaybackTime] = useState(0);
  const [rejectNote, setRejectNote] = useState('');

  const { data: videosData, isLoading, isError, error, refetch } = useVideos({
    profileId: selectedProfileId === 'all' ? undefined : selectedProfileId,
    status: 'cho_duyet_video',
    page: 1,
    pageSize: 50,
  });

  const pendingVideos = videosData?.items || [];
  const currentVideo = pendingVideos[currentIndex] || pendingVideos[0];

  const approveMutation = useApproveVideo();
  const rejectMutation = useRejectVideo();

  // Local state for editable caption & hashtags per video
  const [caption, setCaption] = useState('');
  const [hashtags, setHashtags] = useState<string[]>([]);
  const [isSuggestingCaption, setIsSuggestingCaption] = useState(false);

  useEffect(() => {
    if (currentVideo) {
      setCaption(currentVideo.caption || '');
      setHashtags(currentVideo.hashtags || []);
      setRejectNote('');
    }
  }, [currentVideo?.id]);

  // Adjust index if out of bounds after approval/rejection
  useEffect(() => {
    if (currentIndex >= pendingVideos.length && pendingVideos.length > 0) {
      setCurrentIndex(pendingVideos.length - 1);
    }
  }, [pendingVideos.length, currentIndex]);

  const handleApprove = () => {
    if (!currentVideo) return;
    approveMutation.mutate({
      id: currentVideo.id,
      payload: {
        caption,
        hashtags,
      },
    });
  };

  const handleReject = () => {
    if (!currentVideo) return;
    if (!rejectNote.trim()) {
      showToast('Vui lòng nhập ghi chú để Muse AI và Gemini biết cần sửa gì!', 'warning');
      return;
    }

    rejectMutation.mutate({
      id: currentVideo.id,
      payload: { note: rejectNote },
    });
  };

  const handleSuggestCaption = async () => {
    if (!currentVideo) return;
    setIsSuggestingCaption(true);
    try {
      const res = await apiClient.get<CaptionSuggestResponse>(
        `/videos/${currentVideo.id}/caption/suggest`
      );
      setCaption(res.caption);
      setHashtags(res.hashtags);
      showToast('Đã nhận gợi ý Caption & Hashtags mới từ AI!', 'info');
    } catch (e: any) {
      showToast(e.message || 'Lỗi gợi ý caption', 'error');
    } finally {
      setIsSuggestingCaption(false);
    }
  };

  // Hotkeys
  useHotkeys({
    a: () => {
      if (currentVideo) handleApprove();
    },
    r: () => {
      if (currentVideo) handleReject();
    },
  });

  if (isLoading && pendingVideos.length === 0) {
    return (
      <div className="p-12 text-center text-xs text-on-surface-variant">
        Đang tải danh sách video cần kiểm duyệt...
      </div>
    );
  }

  if (isError) {
    return (
      <div className="p-6 md:p-8 max-w-[1200px] mx-auto w-full" role="alert">
        <p className="font-semibold">Không tải được danh sách video cần duyệt.</p>
        <p className="mt-2 text-sm">{error instanceof Error ? error.message : 'Lỗi kết nối máy chủ'}</p>
        <button className="mt-4 text-primary font-semibold" onClick={() => refetch()}>Tải lại</button>
      </div>
    );
  }

  if (pendingVideos.length === 0) {
    return (
      <div className="p-6 md:p-8 max-w-[1200px] mx-auto w-full">
        <EmptyState
          icon="verified"
          title="Tất cả video đã được kiểm duyệt!"
          description="Hiện tại không có video nào cần duyệt. Khi các tác vụ trong Hàng đợi render xong từ Muse AI, video sẽ xuất hiện tại đây."
        />
      </div>
    );
  }

  return (
    <div className="p-6 md:p-8 flex flex-col gap-6 max-w-[1500px] mx-auto w-full pb-28">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-outline-variant/20">
        <div className="flex flex-col">
          <div className="flex items-center gap-2 text-xs">
            <span className="font-semibold text-primary">
              {currentVideo.profile_name || 'Hồ sơ kênh'}
            </span>
            <span>•</span>
            <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-bold text-[11px]">
              Reels 9:16 Shorts
            </span>
            <span>•</span>
            <span className="font-mono text-on-surface-variant text-xs">
              Mã ID: #REEL-{String(currentVideo.id).padStart(3, '0')}
            </span>
          </div>
          <h1 className="text-xl md:text-2xl font-bold text-on-surface tracking-tight mt-1">
            Duyệt video Reels #{currentVideo.id}: {currentVideo.topic}
          </h1>
        </div>

        {/* Navigator & Hotkeys */}
        <div className="flex items-center gap-4">
          {/* Index controller */}
          <div className="flex items-center gap-2 bg-white px-3 py-1.5 rounded-xl border border-outline-variant/40 shadow-xs text-xs">
            <button
              disabled={currentIndex <= 0}
              onClick={() => setCurrentIndex((prev) => prev - 1)}
              className="p-1 rounded hover:bg-surface-container disabled:opacity-30"
            >
              <span className="material-symbols-outlined text-[18px]">chevron_left</span>
            </button>
            <span className="font-semibold text-on-surface">
              Video {currentIndex + 1} / {pendingVideos.length}
            </span>
            <button
              disabled={currentIndex >= pendingVideos.length - 1}
              onClick={() => setCurrentIndex((prev) => prev + 1)}
              className="p-1 rounded hover:bg-surface-container disabled:opacity-30"
            >
              <span className="material-symbols-outlined text-[18px]">chevron_right</span>
            </button>
          </div>

          {/* Hotkey breadcrumbs */}
          <div className="hidden lg:flex items-center gap-2 text-[11px] text-on-surface-variant bg-surface-container-low px-3 py-1.5 rounded-xl border border-outline-variant/30 font-medium">
            <span>
              <kbd className="px-1.5 py-0.5 bg-white rounded border border-outline-variant/40 font-mono font-bold text-on-surface">
                Space
              </kbd>{' '}
              Phát
            </span>
            <span>•</span>
            <span>
              <kbd className="px-1.5 py-0.5 bg-white rounded border border-outline-variant/40 font-mono font-bold text-primary">
                A
              </kbd>{' '}
              Duyệt
            </span>
            <span>•</span>
            <span>
              <kbd className="px-1.5 py-0.5 bg-white rounded border border-outline-variant/40 font-mono font-bold text-error">
                R
              </kbd>{' '}
              Tạo lại
            </span>
          </div>
        </div>
      </div>

      {/* Main Grid: Left Player, Right Inspection */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: 9:16 Video Player (5 cols) */}
        <div className="lg:col-span-5 flex flex-col gap-4">
          <VideoPlayer
            videoUrl={currentVideo.video_url || `/api/media/videos/${currentVideo.id}`}
            durationSec={currentVideo.duration_sec}
            resolution={currentVideo.resolution}
            fps={currentVideo.fps}
            fileSizeMb={currentVideo.file_size_mb}
            onTimeUpdate={(t) => setPlaybackTime(t)}
          />
        </div>

        {/* Right Column: Scene details & Caption (7 cols) */}
        <div className="lg:col-span-7 flex flex-col gap-5">
          {!!currentVideo.warnings?.length && (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-sm">
              {currentVideo.warnings.map((warning) => (
                <p key={warning}>{warning === 'nhieu_video' ? 'Muse trả nhiều video; hệ thống đã lấy video cuối cùng. Hãy kiểm tra nội dung trước khi duyệt.' : warning}</p>
              ))}
            </div>
          )}
          {currentVideo.muse_reply_text && (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 flex flex-col gap-2">
              <strong className="text-sm">Lời nhắn từ Muse</strong>
              <p className="text-sm whitespace-pre-wrap">{currentVideo.muse_reply_text}</p>
              {currentVideo.muse_chat_url && /^https:\/\/muse\.ai(?:\/|$)/.test(currentVideo.muse_chat_url) && (
                <a href={currentVideo.muse_chat_url} target="_blank" rel="noopener noreferrer" className="text-xs text-primary underline">Mở chat Muse</a>
              )}
            </div>
          )}
          {/* Tóm tắt ý tưởng & Thông điệp */}
          <div className="p-4 rounded-xl bg-white border border-outline-variant/30 shadow-xs flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 text-xs font-bold text-primary uppercase">
                <span className="material-symbols-outlined text-[17px]">lightbulb</span>
                <span>Tóm tắt ý tưởng & Thông điệp</span>
              </div>
              <span className="px-2.5 py-0.5 rounded-full bg-secondary-container text-on-secondary-container text-[11px] font-bold">
                {currentVideo.profile_name || 'Reels Studio'}
              </span>
            </div>
            <p className="text-sm font-medium text-on-surface italic bg-surface-container-low/60 p-3 rounded-lg border-l-4 border-primary">
              "{currentVideo.topic}"
            </p>
            <div className="flex items-center justify-between text-[11px] text-on-surface-variant pt-1">
              <span>Số lượt render lại: {currentVideo.regen_count} / {currentVideo.max_regen}</span>
              <span className="text-emerald-700 font-semibold">Tỉ lệ giữ chân dự kiến: Cao</span>
            </div>
          </div>

          {/* 4 Phân cảnh & Kịch bản lồng tiếng */}
          <SceneAccordion
            scenes={currentVideo.phan_doan}
            currentPlayTime={playbackTime}
          />

          {/* Caption Editor */}
          <CaptionEditor
            caption={caption}
            onChange={(newCap) => setCaption(newCap)}
            onSuggestAnother={handleSuggestCaption}
          />

          {/* Hashtags */}
          <HashtagInput
            hashtags={hashtags}
            onChange={(tags) => setHashtags(tags)}
          />
        </div>
      </div>

      {/* Sticky Bottom Bar */}
      <div className="fixed bottom-0 left-64 right-0 bg-white/95 backdrop-blur-md border-t border-outline-variant/30 py-3.5 px-8 flex flex-col sm:flex-row items-center justify-between gap-4 z-30 shadow-lg">
        <div className="flex items-center gap-3 w-full sm:w-auto">
          <div className="flex items-center gap-1.5 text-xs text-on-surface-variant font-medium whitespace-nowrap">
            <span>Lượt tạo lại:</span>
            <strong className="text-on-surface">
              {currentVideo.regen_count} / {currentVideo.max_regen}
            </strong>
          </div>
          <input
            type="text"
            placeholder="Ghi chú để sửa (ví dụ: đổi giọng cảnh 2 trầm hơn, bỏ bớt chữ...)"
            value={rejectNote}
            onChange={(e) => setRejectNote(e.target.value)}
            className="flex-1 sm:w-96 px-3 py-1.5 text-xs bg-surface-container-low border border-outline-variant/40 rounded-lg focus:outline-none focus:ring-2 focus:ring-error/20"
          />
        </div>

        <div className="flex items-center gap-3 w-full sm:w-auto justify-end">
          <button
            onClick={handleReject}
            disabled={rejectMutation.isPending}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl border border-rose-200 bg-rose-50 text-error text-xs font-bold hover:bg-rose-100 transition-colors shadow-xs disabled:opacity-50"
          >
            <span className="material-symbols-outlined text-[17px]">replay</span>
            <span>{rejectMutation.isPending ? 'Đang gửi...' : 'Từ chối và tạo lại'}</span>
            <kbd className="opacity-70 font-mono text-[10px] ml-1">[R]</kbd>
          </button>

          <button
            onClick={handleApprove}
            disabled={approveMutation.isPending}
            className="flex items-center gap-2 px-6 py-2 rounded-xl bg-primary text-white text-xs font-bold hover:bg-primary-hover shadow-sm transition-all disabled:opacity-50"
          >
            <span className="material-symbols-outlined text-[18px]">rocket_launch</span>
            <span>{approveMutation.isPending ? 'Đang duyệt...' : 'Duyệt và đăng Reels'}</span>
            <kbd className="opacity-80 font-mono text-[10px] ml-1">[A]</kbd>
          </button>
        </div>
      </div>
    </div>
  );
};
