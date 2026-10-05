import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';
import { queryKeys } from '../queryKeys';
import type {
  JobItem,
  JobDetail,
  PaginatedResponse,
  JobConfirmRequest,
} from '../types';
import { showToast } from '../../hooks/useToast';

interface UseJobsParams {
  profileId?: number | 'all';
  status?: string;
  q?: string;
  page?: number;
  pageSize?: number;
}

export function useJobs(params: UseJobsParams = {}) {
  return useQuery<PaginatedResponse<JobItem>>({
    queryKey: queryKeys.jobs.list(params),
    refetchInterval: 2000,
    refetchOnWindowFocus: true,
    queryFn: () =>
      apiClient.get<PaginatedResponse<JobItem>>('/jobs', {
        profile_id: params.profileId,
        status: params.status,
        q: params.q,
        page: params.page || 1,
        page_size: params.pageSize || 20,
      }),
  });
}

export function useJobDetail(id: number | null) {
  return useQuery<JobDetail>({
    queryKey: queryKeys.jobs.detail(id || 0),
    queryFn: () => apiClient.get<JobDetail>(`/jobs/${id}`),
    enabled: !!id,
    refetchInterval: 2000,
    refetchOnWindowFocus: true,
  });
}

export function useRetryJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) =>
      apiClient.post<{ success: boolean; message: string; video: unknown }>(`/jobs/${id}/retry`),
    onSuccess: (data) => {
      showToast(data.message, 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.videos.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Thử lại tác vụ thất bại', 'error');
    },
  });
}

export function useConfirmJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: JobConfirmRequest }) =>
      apiClient.post<{ success: boolean; message: string; post: unknown }>(
        `/posts/${id}/confirm`,
        payload
      ),
    onSuccess: (data) => {
      showToast(data.message, 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Xác nhận trạng thái bài đăng thất bại', 'error');
    },
  });
}

export function useRunNow() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => apiClient.post<{ status: string; message: string }>('/jobs/run-now'),
    onSuccess: (data) => {
      showToast(data.message, 'info');
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Không thể kích hoạt lượt chạy ngay', 'error');
    },
  });
}

export function useTogglePipeline() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (pause: boolean) =>
      apiClient.post<{ pipeline_paused: boolean; message: string }>(
        pause ? '/status/pause' : '/status/resume'
      ),
    onSuccess: (data) => {
      showToast(data.message, data.pipeline_paused ? 'warning' : 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Thao tác tạm dừng/tiếp tục thất bại', 'error');
    },
  });
}

export function useDeleteQueue() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, profileId }: { id?: number; profileId?: number }) =>
      apiClient.delete<{ deleted: number; message: string }>(id !== undefined ? `/jobs/${id}` : `/jobs${profileId !== undefined ? `?profile_id=${profileId}` : ''}`),
    onSuccess: (data) => { showToast(data.message, 'success'); client.invalidateQueries(); },
    onError: (error: Error) => showToast(error.message, 'error'),
  });
}
