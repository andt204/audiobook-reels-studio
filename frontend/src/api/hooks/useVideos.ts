import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';
import { queryKeys } from '../queryKeys';
import type {
  VideoItem,
  PaginatedResponse,
  VideoApproveRequest,
  VideoRejectRequest,
  CaptionSuggestResponse,
} from '../types';
import { showToast } from '../../hooks/useToast';

interface UseVideosParams {
  profileId?: number | 'all';
  status?: string;
  page?: number;
  pageSize?: number;
}

export function useVideos(params: UseVideosParams = {}) {
  return useQuery<PaginatedResponse<VideoItem>>({
    queryKey: queryKeys.videos.list(params),
    refetchInterval: 5000,
    queryFn: () =>
      apiClient.get<PaginatedResponse<VideoItem>>('/videos', {
        profile_id: params.profileId,
        status: params.status || 'cho_duyet_video',
        page: params.page || 1,
        page_size: params.pageSize || 20,
      }),
  });
}

export function useVideo(id: number) {
  return useQuery<VideoItem>({
    queryKey: queryKeys.videos.detail(id),
    queryFn: () => apiClient.get<VideoItem>(`/videos/${id}`),
    enabled: !!id,
  });
}

export function useApproveVideo() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload?: VideoApproveRequest }) =>
      apiClient.post<{ success: boolean; message: string; video: VideoItem; post_id: number }>(
        `/videos/${id}/approve`,
        payload
      ),
    onSuccess: () => {
      showToast('Đã duyệt video thành công! Chuẩn bị đăng lên Reels.', 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.videos.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Duyệt video thất bại', 'error');
    },
  });
}

export function useRejectVideo() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: VideoRejectRequest }) =>
      apiClient.post<{ success: boolean; message: string; action: string; video: VideoItem }>(
        `/videos/${id}/reject`,
        payload
      ),
    onSuccess: (data) => {
      showToast(data.message, data.action === 'regenerating' ? 'info' : 'warning');
      queryClient.invalidateQueries({ queryKey: queryKeys.videos.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Từ chối video thất bại', 'error');
    },
  });
}

export function useCaptionSuggest(id: number) {
  return useQuery<CaptionSuggestResponse>({
    queryKey: [...queryKeys.videos.detail(id), 'caption-suggest'],
    queryFn: () => apiClient.get<CaptionSuggestResponse>(`/videos/${id}/caption/suggest`),
    enabled: !!id,
  });
}
