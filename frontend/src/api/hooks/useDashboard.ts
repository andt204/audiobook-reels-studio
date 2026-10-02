import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';
import { queryKeys } from '../queryKeys';
import type { DashboardData } from '../types';
import { showToast } from '../../hooks/useToast';

export function useDashboard() {
  return useQuery<DashboardData>({
    queryKey: queryKeys.dashboard.all,
    queryFn: () => apiClient.get<DashboardData>('/dashboard'),
    refetchInterval: 15000, // Tự động làm mới mỗi 15 giây
  });
}

export function useSyncDashboard() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => apiClient.post<{ status: string; message: string }>('/dashboard/sync'),
    onSuccess: (data) => {
      showToast(data.message, 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.jobs.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Đồng bộ thất bại', 'error');
    },
  });
}
