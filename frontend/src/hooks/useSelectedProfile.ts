import { useState, useEffect } from 'react';
import { useProfiles } from '../api/hooks/useProfiles';

export function useSelectedProfile() {
  const { data: profiles = [], isLoading, refetch } = useProfiles();

  const [selectedProfileId, setSelectedProfileId] = useState<number | 'all'>(() => {
    const saved = localStorage.getItem('app_selected_profile_id');
    if (!saved) return 'all';
    return saved === 'all' ? 'all' : Number(saved);
  });

  useEffect(() => {
    localStorage.setItem('app_selected_profile_id', String(selectedProfileId));
  }, [selectedProfileId]);

  const selectedProfile =
    selectedProfileId === 'all'
      ? null
      : profiles.find((p) => p.id === selectedProfileId) || profiles[0] || null;

  return {
    profiles,
    isLoading,
    refetch,
    selectedProfileId,
    setSelectedProfileId,
    selectedProfile,
  };
}
