import React from 'react';
import { Outlet } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { Sidebar } from './Sidebar';
import { TopBar } from './TopBar';
import { Toast } from './Toast';
import { useSelectedProfile } from '../../hooks/useSelectedProfile';
import { useStatus } from '../../api/hooks/useStatus';
import { showToast } from '../../hooks/useToast';

export const AppLayout: React.FC = () => {
  const queryClient = useQueryClient();
  const {
    profiles,
    selectedProfileId,
    setSelectedProfileId,
  } = useSelectedProfile();

  const {
    ideasPending,
    videosPending,
    cookieRemainingHours,
    unreadAlerts,
  } = useStatus(selectedProfileId);

  const handleRefresh = () => {
    queryClient.invalidateQueries();
    showToast('Đang làm mới dữ liệu toàn hệ thống...', 'info');
  };

  return (
    <div className="min-h-screen bg-surface flex flex-col">
      {/* Sidebar Navigation */}
      <Sidebar
        pendingIdeasCount={ideasPending}
        pendingVideosCount={videosPending}
      />

      {/* Main Column */}
      <div className="pl-64 flex flex-col min-h-screen">
        {/* TopBar */}
        <TopBar
          profiles={profiles}
          selectedProfileId={selectedProfileId}
          onSelectProfile={setSelectedProfileId}
          cookieRemainingHours={cookieRemainingHours}
          onRefresh={handleRefresh}
          unreadAlertsCount={unreadAlerts}
        />

        {/* Content Outlet */}
        <main className="w-full pt-16 flex-1 bg-surface flex flex-col">
          <Outlet />
        </main>
      </div>

      {/* Floating Notifications */}
      <Toast />
    </div>
  );
};
