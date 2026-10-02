import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';
import { queryKeys } from '../queryKeys';
import type { SystemEvent } from '../types';

export function useEvents(limit = 20, unreadOnly = false) {
  return useQuery<SystemEvent[]>({
    queryKey: queryKeys.events.list(limit),
    queryFn: () =>
      apiClient.get<SystemEvent[]>('/events', {
        limit,
        unread_only: unreadOnly,
      }),
    refetchInterval: 20000,
  });
}

export function useUnreadEventsCount() {
  return useQuery<{ unread: number }>({
    queryKey: queryKeys.events.unread(),
    queryFn: () => apiClient.get<{ unread: number }>('/events/unread'),
    refetchInterval: 10000,
  });
}

export function useMarkEventsRead() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => apiClient.post<{ success: boolean; marked_count: number }>('/events/read-all'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.events.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
  });
}
