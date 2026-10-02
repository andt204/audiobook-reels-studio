/**
 * Standard Query Key Factories for TanStack Query.
 * All query keys follow structured hierarchical scopes.
 * If profileId is 'all' or undefined, it is omitted or set to null for consistent caching.
 */

export const queryKeys = {
  // Profiles
  profiles: {
    all: ['profiles'] as const,
    list: () => [...queryKeys.profiles.all, 'list'] as const,
    detail: (id: number) => [...queryKeys.profiles.all, 'detail', id] as const,
  },

  // Ideas
  ideas: {
    all: ['ideas'] as const,
    lists: () => [...queryKeys.ideas.all, 'list'] as const,
    list: (params: { profileId?: number | 'all'; status?: string; page?: number; pageSize?: number }) => {
      // Normalize 'all' to undefined so key matches cleanly
      const normalized = {
        ...params,
        profileId: params.profileId === 'all' ? undefined : params.profileId,
      };
      return [...queryKeys.ideas.lists(), normalized] as const;
    },
    detail: (id: number) => [...queryKeys.ideas.all, 'detail', id] as const,
  },

  // Videos
  videos: {
    all: ['videos'] as const,
    lists: () => [...queryKeys.videos.all, 'list'] as const,
    list: (params: { profileId?: number | 'all'; status?: string; page?: number; pageSize?: number }) => {
      const normalized = {
        ...params,
        profileId: params.profileId === 'all' ? undefined : params.profileId,
      };
      return [...queryKeys.videos.lists(), normalized] as const;
    },
    detail: (id: number) => [...queryKeys.videos.all, 'detail', id] as const,
  },

  // Jobs
  jobs: {
    all: ['jobs'] as const,
    lists: () => [...queryKeys.jobs.all, 'list'] as const,
    list: (params: { profileId?: number | 'all'; status?: string; q?: string; page?: number; pageSize?: number }) => {
      const normalized = {
        ...params,
        profileId: params.profileId === 'all' ? undefined : params.profileId,
      };
      return [...queryKeys.jobs.lists(), normalized] as const;
    },
    detail: (id: number) => [...queryKeys.jobs.all, 'detail', id] as const,
  },

  // Dashboard
  dashboard: {
    all: ['dashboard'] as const,
  },

  // Status (Global TopBar & Sidebar badges)
  status: {
    all: ['status'] as const,
  },

  // Settings
  settings: {
    all: ['settings'] as const,
  },

  // Events (Notifications)
  events: {
    all: ['events'] as const,
    unread: () => [...queryKeys.events.all, 'unread'] as const,
    list: (limit?: number) => [...queryKeys.events.all, 'list', limit] as const,
  },
};
