import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';
import { queryKeys } from '../queryKeys';
import {
  Idea,
  Profile,
  PaginatedResponse,
  IdeaApproveRequest,
  IdeaRejectRequest,
  IdeaGenerateRequest,
} from '../types';
import { showToast } from '../../hooks/useToast';

interface UseIdeasParams {
  profileId?: number | 'all';
  status?: string;
  page?: number;
  pageSize?: number;
}

export function useIdeas(params: UseIdeasParams = {}) {
  return useQuery({
    queryKey: queryKeys.ideas.list(params),
    queryFn: () =>
      apiClient.get<PaginatedResponse<Idea>>('/ideas', {
        profile_id: params.profileId,
        status: params.status || 'cho_duyet',
        page: params.page || 1,
        page_size: params.pageSize || 20,
      }),
  });
}

export function useGenerateIdea() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (body: IdeaGenerateRequest) =>
      apiClient.post<{ status: string; message: string; idea_id?: number }>('/ideas/generate', body),
    onSuccess: () => {
      showToast('Đã gửi yêu cầu sinh kịch bản tới Gemini...', 'info');
      queryClient.invalidateQueries({ queryKey: queryKeys.ideas.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Lỗi khi kích hoạt sinh ý tưởng', 'error');
    },
  });
}

export function useApproveIdea() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, edits }: { id: number; edits?: IdeaApproveRequest }) =>
      apiClient.post<Idea>(`/ideas/${id}/approve`, edits),
    onMutate: async ({ id }) => {
      // 1. Cancel queries matching ideas scope
      await queryClient.cancelQueries({ queryKey: queryKeys.ideas.all });

      // 2. Snapshot previous queries data matching list key
      const previousQueries = queryClient.getQueriesData<PaginatedResponse<Idea>>({
        queryKey: queryKeys.ideas.lists(),
      });

      // 3. Optimistically remove the approved idea from any active list & decrement total
      queryClient.setQueriesData<PaginatedResponse<Idea>>(
        { queryKey: queryKeys.ideas.lists() },
        (oldData) => {
          if (!oldData) return oldData;
          return {
            ...oldData,
            total: Math.max(0, oldData.total - 1),
            items: oldData.items.filter((item) => item.id !== id),
          };
        }
      );

      return { previousQueries };
    },
    onError: (err: Error, _variables, context) => {
      // Rollback each snapshot
      if (context?.previousQueries) {
        context.previousQueries.forEach(([key, oldData]) => {
          queryClient.setQueryData(key, oldData);
        });
      }
      showToast(err.message || 'Duyệt ý tưởng thất bại. Đã khôi phục.', 'error');
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.ideas.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.videos.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
  });
}

export function useRejectIdea() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, reason }: { id: number; reason?: string }) =>
      apiClient.post<Idea>(`/ideas/${id}/reject`, { reason } as IdeaRejectRequest),
    onMutate: async ({ id }) => {
      await queryClient.cancelQueries({ queryKey: queryKeys.ideas.all });

      const previousQueries = queryClient.getQueriesData<PaginatedResponse<Idea>>({
        queryKey: queryKeys.ideas.lists(),
      });

      queryClient.setQueriesData<PaginatedResponse<Idea>>(
        { queryKey: queryKeys.ideas.lists() },
        (oldData) => {
          if (!oldData) return oldData;
          return {
            ...oldData,
            total: Math.max(0, oldData.total - 1),
            items: oldData.items.filter((item) => item.id !== id),
          };
        }
      );

      return { previousQueries };
    },
    onError: (err: Error, _variables, context) => {
      if (context?.previousQueries) {
        context.previousQueries.forEach(([key, oldData]) => {
          queryClient.setQueryData(key, oldData);
        });
      }
      showToast(err.message || 'Từ chối ý tưởng thất bại', 'error');
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.ideas.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
  });
}

export function useUpdateIdea() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<Idea> }) =>
      apiClient.put<Idea>(`/ideas/${id}`, data),
    onSuccess: (updated) => {
      showToast('Đã lưu kịch bản ý tưởng thành công', 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.ideas.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Lưu kịch bản thất bại', 'error');
    },
  });
}

export function useResumeIdeas() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (profileId: number) =>
      apiClient.post<Profile>(`/profiles/${profileId}/resume`),
    onSuccess: () => {
      showToast('Đã bỏ tạm dừng tự sinh kịch bản thành công', 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Thao tác thất bại', 'error');
    },
  });
}
