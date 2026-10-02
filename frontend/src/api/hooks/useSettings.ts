import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';
import { queryKeys } from '../queryKeys';
import type { SettingsResponse } from '../types';
import { showToast } from '../../hooks/useToast';

export function useSettings() {
  return useQuery<SettingsResponse>({
    queryKey: queryKeys.settings.all,
    queryFn: () => apiClient.get<SettingsResponse>('/settings'),
  });
}

export function useUpdateSettings() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (updates: Partial<SettingsResponse>) =>
      apiClient.put<SettingsResponse>('/settings', updates),
    onSuccess: () => {
      showToast('Đã lưu cấu hình hệ thống thành công!', 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.settings.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Lưu cấu hình thất bại', 'error');
    },
  });
}

export function useUploadCookie() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => {
      const formData = new FormData();
      formData.append('file', file);
      return apiClient.upload<{ status: string; message: string }>('/settings/cookie', formData);
    },
    onSuccess: (data) => {
      showToast(data.message, 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.settings.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Tải cookie thất bại', 'error');
    },
  });
}

export function useCleanupStorage() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (days?: number) =>
      apiClient.post<{ status: string; deleted_count: number; freed_mb: number; message: string }>(
        `/settings/cleanup${days !== undefined ? `?days=${days}` : ''}`
      ),
    onSuccess: (data) => {
      showToast(data.message, 'success');
      queryClient.invalidateQueries({ queryKey: queryKeys.settings.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
    },
    onError: (err: Error) => {
      showToast(err.message || 'Dọn dẹp lưu trữ thất bại', 'error');
    },
  });
}

export function useTestService() {
  return useMutation({
    mutationFn: (service: 'gemini' | 'telegram') =>
      apiClient.post<{ status: string; message: string }>(`/settings/test/${service}`),
    onSuccess: (data) => {
      showToast(data.message, 'success');
    },
    onError: (err: Error) => {
      showToast(err.message || 'Kiểm tra kết nối thất bại', 'error');
    },
  });
}
