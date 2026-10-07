export type IdeaStatus = 'cho_duyet' | 'da_duyet' | 'tu_choi' | 'bo_qua';

export type VideoStatus =
  | 'cho_tao'
  | 'dang_tao'
  | 'cho_duyet_video'
  | 'da_duyet'
  | 'tu_choi_video'
  | 'cho_dang'
  | 'dang_dang'
  | 'da_dang'
  | 'dang_chua_ro'
  | 'cho_xep_lich'
  | 'da_xep_gio'
  | 'dang_len_lich'
  | 'da_len_lich'
  | 'dang_huy'
  | 'huy_chua_ro'
  | 'da_huy'
  | 'loi';

export type PostStatus =
  | 'cho_dang'
  | 'dang_dang'
  | 'da_dang'
  | 'dang_chua_ro'
  | 'cho_xep_lich'
  | 'da_xep_gio'
  | 'dang_len_lich'
  | 'da_len_lich'
  | 'dang_huy'
  | 'huy_chua_ro'
  | 'da_huy'
  | 'loi';

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface Profile {
  id: number;
  name: string;
  chu_de_co_dinh: string;
  boi_canh: string;
  giong_van: string;
  prompt_mau: string;
  tu_khoa: string[];
  so_tu_min: number;
  so_tu_max: number;
  han_muc_ngay: number;
  facebook_page_target?: string;
  active: boolean;
  reject_streak: number;
  is_paused: boolean;
  created_at: string;
  updated_at: string;
}

export interface Idea {
  id: number;
  profile_id: number;
  profile_name?: string;
  chu_de: string;
  the_loai: string;
  thong_diep: string;
  dien_bien: string[];
  cau_chot: string;
  sach_tham_khao?: string;
  status: IdeaStatus;
  ly_do_tu_choi?: string;
  reject_streak?: number;
  draft_edit?: string;
  created_at: string;
  updated_at: string;
}

export interface PhanDoanItem {
  segment_index: number;
  time_range: string;
  animation: string;
  loi_thoai: string;
  word_count: number;
}

export interface VideoItem {
  muse_reply_text?: string;
  muse_chat_url?: string;
  chat_url?: string;
  warnings?: string[];
  id: number;
  idea_id: number;
  profile_id: number;
  profile_name?: string;
  status: VideoStatus;
  topic: string;
  phan_doan: PhanDoanItem[];
  caption: string;
  hashtags: string[];
  video_url?: string;
  duration_sec: number;
  resolution: string;
  fps: number;
  file_size_mb: number;
  regen_count: number;
  max_regen: number;
  review_note?: string;
  full_prompt_text?: string;
  attempt?: number;
  started_at?: string;
  finished_at?: string;
  error_type?: string;
  error_message?: string;
  created_at: string;
  updated_at: string;
}

export interface JobItem {
  id: number; // Video ID (canonical job ID)
  post_id?: number; // Optional Post ID when post is created
  scheduled_at?: string;
  schedule_owner?: string;
  generation?: number;
  batch_id?: number;
  schedule_state?: string;
  publish_sent_at?: string;
  task_code: string;
  topic: string;
  book_title?: string;
  profile_name: string;
  status: VideoStatus;
  created_at: string;
  updated_at: string;
  logs?: string[];
  screenshot_url?: string;
  platform_post_url?: string;
  error_code?: string;
  error_description?: string;
  retry_at?: string | null;
  review_note?: string;
}

export type JobDetail = JobItem;

export interface DashboardData {
  stats: {
    ideas_pending: number;
    videos_pending: number;
    posted_today: number;
    daily_limit: number;
    errors_count: number;
  };
  pipeline: {
    phase1_ideas: number;
    phase2_rendering: number;
    phase3_video_review: number;
    phase4_posted: number;
  };
  activity: Array<{
    id: number;
    title: string;
    channel: string;
    time_ago: string;
    level: 'info' | 'warning' | 'error' | 'success';
  }>;
  services: {
    storage_used_gb: number;
    storage_total_gb: number;
    video_count: number;
    gemini_status: string;
    muse_worker_status: string;
    publisher_status: string;
    cookie_status: string;
    cookie_remaining_hours: number;
  };
}

export interface AppSettings {
  pipeline: {
    publish_mode?: 'app' | 'manual';
    auto_mode: boolean;
    max_concurrent: number;
    video_timeout_min: number;
    action_delay_min: number;
    action_delay_max: number;
  };
  review: {
    summary_remind_hours: number;
    summary_expire_days: number;
    max_reject_streak: number;
    max_video_regen: number;
  };
  storage: {
    auto_cleanup_days: number;
    video_folder_size_mb: number;
    max_storage_mb: number;
  };
  muse_session_valid: boolean;
  muse_cookie_expiry?: string;
  gemini_connected: boolean;
  telegram_connected: boolean;
  telegram_chat_id?: string;
  pipeline_paused?: boolean;
}

export type SettingsResponse = AppSettings;

export interface StatusOverviewResponse {
  ideas_pending: number;
  videos_pending: number;
  errors_count: number;
  cookie_status: 'valid' | 'warning' | 'expired';
  cookie_remaining_hours: number;
  pipeline_paused: boolean;
  unread_alerts: number;
}

export interface SystemEvent {
  id: number;
  ref_type?: 'idea' | 'video' | 'post' | 'system';
  ref_id?: number;
  event_type?: string;
  level: 'info' | 'warning' | 'error' | 'success';
  message: string;
  details?: string;
  is_read: boolean;
  created_at: string;
}

// DTOs for requests and responses
export interface IdeaGenerateRequest {
  profile_id: number;
  keywords?: string[];
}

export interface IdeaApproveRequest {
  topic?: string;
  message?: string;
  outline?: string;
  closing_line?: string;
}

export interface IdeaRejectRequest {
  reason?: string;
}

export interface VideoApproveRequest {
  caption?: string;
  hashtags?: string[];
}

export interface VideoRejectRequest {
  note: string; // bắt buộc
}

export interface CaptionSuggestResponse {
  caption: string;
  hashtags: string[];
}

export interface JobConfirmRequest {
  result: 'posted' | 'retry_publish';
  platform_post_url?: string;
}

export interface SettingsUpdate {
  pipeline?: Partial<AppSettings['pipeline']>;
  review?: Partial<AppSettings['review']>;
  storage?: Partial<AppSettings['storage']>;
  telegram_chat_id?: string;
}
