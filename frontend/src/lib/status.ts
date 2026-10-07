import { IdeaStatus, VideoStatus } from '../api/types';

export interface StatusMeta {
  label: string;
  badgeClass: string;
  dotClass?: string;
  icon?: string;
}

export const IDEA_STATUS_MAP: Record<IdeaStatus, StatusMeta> = {
  cho_duyet: {
    label: 'Chờ duyệt',
    badgeClass: 'bg-amber-50 text-amber-700 border-amber-200',
    dotClass: 'bg-amber-500',
    icon: 'hourglass_empty',
  },
  da_duyet: {
    label: 'Đã duyệt',
    badgeClass: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    dotClass: 'bg-indigo-500',
    icon: 'check_circle',
  },
  tu_choi: {
    label: 'Từ chối',
    badgeClass: 'bg-rose-50 text-rose-700 border-rose-200',
    dotClass: 'bg-rose-500',
    icon: 'cancel',
  },
  bo_qua: {
    label: 'Đã bỏ qua',
    badgeClass: 'bg-slate-100 text-slate-600 border-slate-200',
    dotClass: 'bg-slate-400',
    icon: 'schedule',
  },
};

export const VIDEO_STATUS_MAP: Record<VideoStatus, StatusMeta> = {
  cho_xep_lich: {label:'Chờ xếp lịch',badgeClass:'bg-cyan-50 text-cyan-700 border-cyan-200'},
  da_xep_gio: {label:'Đã xếp giờ',badgeClass:'bg-cyan-50 text-cyan-700 border-cyan-200'},
  dang_len_lich: {label:'Đang giao lịch',badgeClass:'bg-cyan-50 text-cyan-700 border-cyan-200'},
  da_len_lich: {label:'Muse đã nhận lịch',badgeClass:'bg-cyan-50 text-cyan-700 border-cyan-200'},
  dang_huy: {label:'Đang hủy lịch',badgeClass:'bg-cyan-50 text-cyan-700 border-cyan-200'},
  huy_chua_ro: {label:'Hủy chưa rõ',badgeClass:'bg-cyan-50 text-cyan-700 border-cyan-200'},
  da_huy: {label:'Đã hủy',badgeClass:'bg-cyan-50 text-cyan-700 border-cyan-200'},

  cho_tao: {
    label: 'Chờ tạo',
    badgeClass: 'bg-slate-50 text-slate-700 border-slate-200',
    dotClass: 'bg-slate-400',
    icon: 'queue',
  },
  dang_tao: {
    label: 'Đang tạo video',
    badgeClass: 'bg-blue-50 text-blue-700 border-blue-200',
    dotClass: 'bg-blue-500 animate-pulse',
    icon: 'sync',
  },
  cho_duyet_video: {
    label: 'Chờ duyệt video',
    badgeClass: 'bg-amber-50 text-amber-700 border-amber-200',
    dotClass: 'bg-amber-500',
    icon: 'slideshow',
  },
  da_duyet: {
    label: 'Đã duyệt video',
    badgeClass: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    dotClass: 'bg-indigo-500',
    icon: 'verified',
  },
  tu_choi_video: {
    label: 'Từ chối tạo lại',
    badgeClass: 'bg-rose-50 text-rose-700 border-rose-200',
    dotClass: 'bg-rose-500',
    icon: 'replay',
  },
  cho_dang: {
    label: 'Chờ đăng Reels',
    badgeClass: 'bg-cyan-50 text-cyan-700 border-cyan-200',
    dotClass: 'bg-cyan-500',
    icon: 'schedule_send',
  },
  dang_dang: {
    label: 'Đang đăng',
    badgeClass: 'bg-purple-50 text-purple-700 border-purple-200',
    dotClass: 'bg-purple-500 animate-pulse',
    icon: 'upload',
  },
  da_dang: {
    label: 'Đã đăng thành công',
    badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    dotClass: 'bg-emerald-500',
    icon: 'check_circle',
  },
  dang_chua_ro: {
    label: 'Cần xác nhận',
    badgeClass: 'bg-orange-50 text-orange-700 border-orange-200',
    dotClass: 'bg-orange-500',
    icon: 'help',
  },
  loi: {
    label: 'Lỗi sự cố',
    badgeClass: 'bg-rose-50 text-rose-700 border-rose-200',
    dotClass: 'bg-rose-500',
    icon: 'error',
  },
};

export function getIdeaStatusMeta(status: IdeaStatus): StatusMeta {
  return IDEA_STATUS_MAP[status] || { label: status, badgeClass: 'bg-slate-100 text-slate-700 border-slate-200' };
}

export function getVideoStatusMeta(status: VideoStatus): StatusMeta {
  return VIDEO_STATUS_MAP[status] || { label: status, badgeClass: 'bg-slate-100 text-slate-700 border-slate-200' };
}
