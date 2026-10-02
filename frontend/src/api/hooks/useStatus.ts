import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../client';
import { queryKeys } from '../queryKeys';
import { StatusOverviewResponse } from '../types';

const DEFAULT_STATUS: StatusOverviewResponse = {
  ideas_pending: 0,
  videos_pending: 0,
  errors_count: 0,
  cookie_status: 'valid',
  cookie_remaining_hours: 24,
  pipeline_paused: false,
  unread_alerts: 0,
};

export function useStatus(profileId?: number | 'all') {
  const normalizedProfileId = profileId === 'all' ? undefined : profileId;
  const query = useQuery({
    queryKey: normalizedProfileId
      ? [...queryKeys.status.all, normalizedProfileId]
      : queryKeys.status.all,
    queryFn: async () => {
      return apiClient.get<StatusOverviewResponse>('/status', {
        profile_id: normalizedProfileId,
      });
    },
    refetchInterval: 10_000, // Poll every 10s for real-time alerts & cookie status
    refetchOnWindowFocus: true,
  });

  const data = query.data ?? DEFAULT_STATUS;

  return {
    ...query,
    status: data,
    ideasPending: data.ideas_pending,
    videosPending: data.videos_pending,
    errorsCount: data.errors_count,
    cookieStatus: data.cookie_status,
    cookieRemainingHours: data.cookie_remaining_hours,
    pipelinePaused: data.pipeline_paused,
    unreadAlerts: data.unread_alerts,
  };
}
