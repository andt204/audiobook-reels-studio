import React from 'react';
import { IdeaStatus, VideoStatus } from '../api/types';
import { getIdeaStatusMeta, getVideoStatusMeta } from '../lib/status';

interface StatusBadgeProps {
  status: IdeaStatus | VideoStatus;
  type?: 'idea' | 'video';
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  type = 'idea',
  className = '',
}) => {
  const meta = type === 'idea' ? getIdeaStatusMeta(status as IdeaStatus) : getVideoStatusMeta(status as VideoStatus);

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${meta.badgeClass} ${className}`}
    >
      {meta.dotClass && <span className={`h-1.5 w-1.5 rounded-full ${meta.dotClass}`} />}
      {meta.label}
    </span>
  );
};
