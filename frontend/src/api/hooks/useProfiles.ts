import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../client';
import { queryKeys } from '../queryKeys';
import type { Profile } from '../types';

export function useProfiles() {
  return useQuery<Profile[]>({
    queryKey: queryKeys.profiles.list(),
    queryFn: () => apiClient.get<Profile[]>('/profiles'),
  });
}

export function useProfile(id: number) {
  return useQuery<Profile>({
    queryKey: queryKeys.profiles.detail(id),
    queryFn: () => apiClient.get<Profile>(`/profiles/${id}`),
    enabled: !!id,
  });
}

export function useCreateProfile() {
  const queryClient = useQueryClient();

  return useMutation<Profile, Error, Partial<Profile>>({
    mutationFn: (data) => apiClient.post<Profile>('/profiles', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
    },
  });
}

export function useUpdateProfile() {
  const queryClient = useQueryClient();

  return useMutation<Profile, Error, { id: number; data: Partial<Profile> }>({
    mutationFn: ({ id, data }) => apiClient.put<Profile>(`/profiles/${id}`, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.detail(id) });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard.all });
    },
  });
}

export function useDeleteProfile() {
  const queryClient = useQueryClient();

  return useMutation<{ success: boolean; message: string }, Error, number>({
    mutationFn: (id) => apiClient.delete<{ success: boolean; message: string }>(`/profiles/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
  });
}

export function useDuplicateProfile() {
  const queryClient = useQueryClient();

  return useMutation<Profile, Error, number>({
    mutationFn: (id) => apiClient.post<Profile>(`/profiles/${id}/duplicate`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
  });
}

export function useResumeProfile() {
  const queryClient = useQueryClient();

  return useMutation<Profile, Error, number>({
    mutationFn: (id) => apiClient.post<Profile>(`/profiles/${id}/resume`),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.profiles.detail(id) });
      queryClient.invalidateQueries({ queryKey: queryKeys.status.all });
    },
  });
}
