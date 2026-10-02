import { DashboardData, Idea, Profile, VideoItem, JobItem, AppSettings } from './types';

export const INITIAL_PROFILES: Profile[] = [
  {
    id: 1,
    name: 'Tủ Sách Tri Thức (Kênh chính)',
    chu_de_co_dinh: 'Sách kinh điển, phát triển bản thân, tư duy tối giản, tài chính cá nhân',
    boi_canh: 'Không gian làm việc tối giản, ánh sáng tự nhiên ấm áp, sách giấy cổ điển, tách trà, màu sắc cinematic trầm tĩnh, phong cách Studio Ghibli kết hợp Scandinavian.',
    giong_van: 'Trầm ấm, chiêm nghiệm, thuyết phục và truyền cảm hứng',
    prompt_mau: 'Bạn là biên kịch video ngắn chuyên nghiệp cho Tủ Sách Tri Thức.\nHãy viết một kịch bản 9:16 hấp dẫn về cuốn sách thuộc chủ đề {topic}.\n- Cốt lõi thông điệp: {message}\n- Diễn biến 4 phân cảnh visual: {outline}\n- Câu chốt truyền cảm hứng: {closing_line}\n- Tránh lặp lại các chủ đề: {used_topics}\n- Từ khóa ưu tiên: {keywords}',
    tu_khoa: ['TriếtLýSống', 'TâmLýHọc', 'KỷLuật', 'TựDoTàiChính', 'ĐọcSáchMỗiNgày'],
    so_tu_min: 12,
    so_tu_max: 15,
    han_muc_ngay: 5,
    active: true,
    reject_streak: 0,
    is_paused: false,
    created_at: '2026-10-01T08:00:00Z',
    updated_at: '2026-10-02T08:00:00Z',
  },
  {
    id: 2,
    name: 'Tâm Lý Học Ứng Dụng',
    chu_de_co_dinh: 'Giải mã hành vi con người qua các nghiên cứu tâm lý kinh điển và thí nghiệm xã hội.',
    boi_canh: 'Phòng làm việc tối giản, góc đọc sách học thuật hiện đại, tone màu lạnh, đồ họa tri thức sắc sảo.',
    giong_van: 'Khoa học, sắc bén, kích thích tò mò',
    prompt_mau: 'Kịch bản tâm lý 9:16 về chủ đề {topic}.\nThông điệp: {message}\nDiễn biến 4 cảnh: {outline}\nCâu chốt: {closing_line}\nChủ đề đã dùng: {used_topics}\nTừ khóa: {keywords}',
    tu_khoa: ['TâmLýHọc', 'HànhVi', 'KhoaHọcNãoBộ', 'PhátTriểnTưDuy'],
    so_tu_min: 12,
    so_tu_max: 15,
    han_muc_ngay: 3,
    active: true,
    reject_streak: 0,
    is_paused: false,
    created_at: '2026-10-01T08:00:00Z',
    updated_at: '2026-10-02T08:00:00Z',
  },
  {
    id: 3,
    name: 'Kinh Doanh & Khởi Nghiệp',
    chu_de_co_dinh: 'Kinh nghiệm thương trường, bài học từ các CEO và sách quản trị doanh nghiệp hiện đại.',
    boi_canh: 'Văn phòng hiện đại trên cao, phong cách tối giản thanh lịch, ánh hoàng hôn thành phố.',
    giong_van: 'Mạnh mẽ, quyết đoán, thực tế',
    prompt_mau: 'Kịch bản khởi nghiệp 9:16 về {topic}.\n{message}\n{outline}\n{closing_line}\nTránh: {used_topics}\nTừ khóa: {keywords}',
    tu_khoa: ['KinhDoanh', 'KhởiNghiệp', 'LãnhĐạo', 'ĐầuTư'],
    so_tu_min: 12,
    so_tu_max: 15,
    han_muc_ngay: 2,
    active: false,
    reject_streak: 0,
    is_paused: false,
    created_at: '2026-10-01T08:00:00Z',
    updated_at: '2026-10-02T08:00:00Z',
  }
];

export const INITIAL_IDEAS: Idea[] = [
  {
    id: 1,
    profile_id: 1,
    profile_name: 'Tủ Sách Tri Thức',
    chu_de: 'Tâm lý học về tiền: Tại sao người giàu lại giản dị?',
    the_loai: 'TÂM LÝ HỌC TÀI CHÍNH',
    thong_diep: 'Sự giàu có thực sự là những gì bạn không nhìn thấy - tự do tài chính quan trọng hơn vẻ hào nhoáng bề ngoài.',
    dien_bien: [
      'Người đàn ông lái xe bình dân bước vào quán cà phê cổ điển, ánh sáng ấm áp.',
      'Sự đối lập với những người mua sắm phô trương vì áp lực ánh nhìn xã hội.',
      'Đồ thị nhỏ minh họa lãi kép và sự an tâm trong tâm trí khi có quỹ dự phòng.',
      'Cuốn sách mở ra cùng tách trà thơm, chữ "Tự do" nổi bật trên trang giấy.'
    ],
    cau_chot: 'Tiền bạc mang lại giá trị lớn nhất khi nó cho bạn quyền tự quyết định thời gian của đời mình.',
    sach_tham_khao: 'The Psychology of Money (Morgan Housel)',
    status: 'cho_duyet',
    reject_streak: 0,
    created_at: '2026-10-02T08:15:00Z',
    updated_at: '2026-10-02T08:15:00Z',
  },
  {
    id: 2,
    profile_id: 1,
    profile_name: 'Tủ Sách Tri Thức',
    chu_de: 'Hiệu ứng Dunning-Kruger: Càng biết ít càng tưởng mình giỏi',
    the_loai: 'PHÁT TRIỂN BẢN THÂN',
    thong_diep: 'Sự tự tin mù quáng là rào cản lớn nhất của trí tuệ thực thụ. Khiêm tốn mở ra cánh cửa học hỏi.',
    dien_bien: [
      'Hình ảnh ngọn núi "Đỉnh cao ngốc nghếch" khi mới học 1 ngày.',
      'Cú trượt dài vào thung lũng tuyệt vọng khi nhận ra biển kiến thức.',
      'Sự khiêm tốn của các học giả vĩ đại trong thư viện cổ kính.',
      'Hành động: Tự hỏi "Điều gì mình chưa biết?" mỗi sáng.'
    ],
    cau_chot: 'Kẻ dại dột tự cho mình là khôn ngoan, nhưng người khôn ngoan biết mình dại dột.',
    sach_tham_khao: 'Think Again (Adam Grant)',
    status: 'cho_duyet',
    reject_streak: 0,
    created_at: '2026-10-02T09:00:00Z',
    updated_at: '2026-10-02T09:00:00Z',
  },
  {
    id: 3,
    profile_id: 1,
    profile_name: 'Tủ Sách Tri Thức',
    chu_de: 'Nghệ thuật tập trung sâu (Deep Work): 90 phút thay đổi sự nghiệp',
    the_loai: 'HIỆU SUẤT CÔNG VIỆC',
    thong_diep: 'Khả năng làm việc không gián đoạn là siêu năng lực hiếm có trong thế giới tràn ngập phiền nhiễu số.',
    dien_bien: [
      'Cảnh mở đầu: Điện thoại liên tục rung thông báo đẩy, ánh mắt mệt mỏi.',
      'Hành động tắt Wi-Fi, đặt đồng hồ Pomodoro cơ học điểm 90 phút.',
      'Bàn làm việc gọn gàng, dòng chảy suy nghĩ tập trung cao độ (Flow State).',
      'Thành quả công việc hoàn thành với chất lượng vượt trội.'
    ],
    cau_chot: 'Ai kiểm soát được sự chú ý của mình, người đó kiểm soát được cả tương lai.',
    sach_tham_khao: 'Deep Work (Cal Newport)',
    status: 'cho_duyet',
    reject_streak: 0,
    created_at: '2026-10-02T09:30:00Z',
    updated_at: '2026-10-02T09:30:00Z',
  }
];

export const INITIAL_VIDEOS: VideoItem[] = [
  {
    id: 89,
    idea_id: 1,
    profile_id: 1,
    profile_name: 'Tủ Sách Tri Thức',
    status: 'cho_duyet_video',
    topic: 'Nghệ thuật tối giản: Bớt đi để có nhiều hơn',
    duration_sec: 20,
    resolution: '1080 x 1920 (9:16)',
    fps: 60,
    file_size_mb: 24.5,
    regen_count: 1,
    max_regen: 2,
    video_url: 'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4',
    phan_doan: [
      {
        segment_index: 1,
        time_range: '0:00 - 0:05',
        animation: 'Góc phòng làm việc gọn gàng, ánh sáng tự nhiên qua rèm cửa, tách trà sủi bọt khói nhẹ, phong cách cinematic mộc mạc tối giản, tông màu ấm trầm.',
        loi_thoai: 'Bạn có bao giờ cảm thấy kiệt sức ngay cả khi không làm gì cả?',
        word_count: 14,
      },
      {
        segment_index: 2,
        time_range: '0:05 - 0:10',
        animation: 'Mặt bàn chất đầy đồ dùng không cần thiết, đôi tay nhẹ nhàng dọn dẹp từng món vào hộp carton.',
        loi_thoai: 'Đó là vì căn phòng và tâm trí của bạn chứa quá nhiều thứ dư thừa.',
        word_count: 15,
      },
      {
        segment_index: 3,
        time_range: '0:10 - 0:15',
        animation: 'Chuyển cảnh mượt sang cuốn sách mở trên bàn gỗ mộc, dòng chữ "Tối giản" hiện rõ.',
        loi_thoai: 'Mỗi món đồ bạn mua không chỉ tốn tiền, mà nó còn lấy đi năng lượng chăm sóc.',
        word_count: 15,
      },
      {
        segment_index: 4,
        time_range: '0:15 - 0:20',
        animation: 'Nhân vật mỉm cười nhẹ nhõm, ánh sáng chiều ấm áp lan tỏa khắp gian phòng thoáng đãng.',
        loi_thoai: 'Hãy buông bỏ để nhường chỗ cho sự an yên đích thực trong tâm hồn bạn nhé.',
        word_count: 15,
      }
    ],
    caption: 'Đôi khi buông bỏ một vài thói quen vụn vặt lại là cách nhanh nhất để lấy lại tự do cho bản thân... 🌿 Đọc chậm lại, sống sâu hơn.\n\nCuốn sách này đã thay đổi hoàn toàn cách tôi nhìn nhận về không gian sống của mình. Bạn đã thử dọn dẹp tâm trí vào cuối tuần chưa? ✨',
    hashtags: ['SachNoi', 'ToiGian', 'TriThuc', 'PhatTrienBanThan', 'ReelsVietnam'],
    review_note: 'Cần nhấn mạnh hơn câu kết ở phân đoạn 4',
    full_prompt_text: 'Tạo video 9:16 về Nghệ thuật tối giản, 4 phân đoạn, phong cách cinematic ấm áp.',
    attempt: 2,
    started_at: '2026-10-02T09:20:00Z',
    finished_at: '2026-10-02T09:40:00Z',
    created_at: '2026-10-02T09:15:00Z',
    updated_at: '2026-10-02T09:45:00Z',
  }
];

export const INITIAL_JOBS: JobItem[] = [
  {
    id: 1,
    post_id: undefined,
    task_code: '#REEL-104',
    topic: 'Tư duy nhanh và chậm',
    book_title: 'Chương 3: Ảo tưởng về sự thấu suốt và tâm lý đám đông',
    profile_name: 'Tủ Sách Tri Thức',
    status: 'loi',
    created_at: '2026-10-02T08:30:00Z',
    updated_at: '2026-10-02T09:00:00Z',
    error_code: 'COOKIE_HET_HAN',
    error_description: 'Cookie tài khoản hết hạn lúc 14:16. Cần cập nhật cookie mới.',
    screenshot_url: 'https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=800&auto=format&fit=crop&q=60',
    logs: [
      '[14:15:22] [PIPELINE] Bắt đầu tiến trình tự động tải lên Reels...',
      '[14:15:29] [MEDIA] Đã kết xuất video hoàn tất (1080x1920, 48s, h264).',
      '[14:15:45] [BROWSER] Điều hướng tới giao diện Muse AI Studio...',
      '[14:15:52] [AUTH] Nạp tệp c_user, xs cookie từ kho lưu trữ bảo mật.',
      '[14:16:02] [ERROR] Session expired. Checkpoint yêu cầu đăng nhập lại.'
    ]
  },
  {
    id: 2,
    task_code: '#REEL-109',
    topic: 'Tư duy phản biện 4.0',
    book_title: 'Bẫy logic thường gặp trong tranh luận thường nhật',
    profile_name: 'Tâm Lý Học Ứng Dụng',
    status: 'cho_duyet_video',
    created_at: '2026-10-02T09:10:00Z',
    updated_at: '2026-10-02T09:40:00Z',
    logs: [
      '[09:10:00] [GEMINI] Phase 2 prompt generation: OK.',
      '[09:25:00] [MUSE] Render hoàn tất: 20s (1080x1920).',
      '[09:40:00] [SYSTEM] Chờ người dùng duyệt video.'
    ]
  },
  {
    id: 3,
    task_code: '#REEL-108',
    topic: 'Thói quen nguyên tử (Atomic Habits)',
    book_title: 'Quy tắc 2 phút để đánh bại sự trì hoãn mãn tính',
    profile_name: 'Kinh Doanh & Khởi Nghiệp',
    status: 'dang_tao',
    created_at: '2026-10-02T09:30:00Z',
    updated_at: '2026-10-02T09:50:00Z',
    logs: [
      '[09:30:00] [QUEUE] Worker 1 tiếp nhận task.',
      '[09:35:00] [MUSE] Đang nạp prompt 4 phân đoạn...',
      '[09:45:00] [MUSE] Đang render video: 70%'
    ]
  },
  {
    id: 4,
    post_id: 12,
    task_code: '#REEL-107',
    topic: 'Nhà giả kim (The Alchemist)',
    book_title: 'Khi bạn khao khát một điều gì đó, cả vũ trụ sẽ hợp lực giúp bạn',
    profile_name: 'Tủ Sách Tri Thức',
    status: 'da_dang',
    created_at: '2026-10-02T07:30:00Z',
    updated_at: '2026-10-02T08:00:00Z',
    logs: [
      '[07:30:00] Bắt đầu đăng video.',
      '[07:55:00] Đăng video thành công.',
      '[08:00:00] Chụp screenshot xác thực nhãn AI: Hợp lệ.'
    ]
  },
  {
    id: 5,
    post_id: 11,
    task_code: '#REEL-106',
    topic: 'Sức mạnh của hiện tại',
    book_title: 'Giải phóng tâm trí khỏi những dằn vặt quá khứ',
    profile_name: 'Tâm Lý Học Ứng Dụng',
    status: 'dang_chua_ro',
    created_at: '2026-10-02T06:30:00Z',
    updated_at: '2026-10-02T07:00:00Z',
    logs: [
      '[06:30:00] Publisher gửi video.',
      '[07:00:00] Mạng chập chờn khi chờ xác nhận URL bài đăng.'
    ]
  }
];

export const INITIAL_DASHBOARD: DashboardData = {
  stats: {
    ideas_pending: 8,
    videos_pending: 4,
    posted_today: 3,
    daily_limit: 5,
    errors_count: 2
  },
  pipeline: {
    phase1_ideas: 8,
    phase2_rendering: 3,
    phase3_video_review: 4,
    phase4_posted: 18
  },
  activity: [
    {
      id: 1,
      title: 'Reels "Bài học từ Nhà Giả Kim - Đừng sợ thất bại" đã được đăng',
      channel: 'Instagram & Facebook Reels • ID: #REEL-4482',
      time_ago: '10 phút trước',
      level: 'success'
    },
    {
      id: 2,
      title: 'Ý tưởng #108 được duyệt và chuyển sang hàng đợi tạo video tự động',
      channel: 'Chủ đề: Sách "Tâm Lý Học Về Tiền" (Chương 4)',
      time_ago: '28 phút trước',
      level: 'info'
    },
    {
      id: 3,
      title: 'Video #094 cần tạo lại: giọng đọc chưa khớp nhịp phân cảnh 3',
      channel: 'AI Voiceover (Minh Quân TTS) lệch 1.8 giây ở 00:14',
      time_ago: '42 phút trước',
      level: 'warning'
    },
    {
      id: 4,
      title: 'Phát hiện cảnh báo: Phiên đăng nhập Muse AI sắp hết hạn',
      channel: 'Cookie tài khoản Fanpage cần gia hạn trước 23:59 hôm nay',
      time_ago: '1 giờ trước',
      level: 'error'
    },
    {
      id: 5,
      title: 'Hoàn tất sinh video "Nghệ Thuật Tập Trung - Deep Work"',
      channel: 'Đã thêm phụ đề tự động (Yellow Highlight) và BGM Lofi',
      time_ago: '1 giờ 15 phút trước',
      level: 'info'
    }
  ],
  services: {
    storage_used_gb: 68.4,
    storage_total_gb: 100.0,
    video_count: 142,
    gemini_status: 'Hoạt động',
    muse_worker_status: 'Sẵn sàng',
    publisher_status: 'Trực tuyến',
    cookie_status: 'Cần gia hạn',
    cookie_remaining_hours: 7.3
  }
};

export const INITIAL_SETTINGS: AppSettings = {
  pipeline: {
    auto_mode: false,
    max_concurrent: 2,
    video_timeout_min: 15,
    action_delay_min: 2,
    action_delay_max: 6
  },
  review: {
    summary_remind_hours: 12,
    summary_expire_days: 3,
    max_reject_streak: 3,
    max_video_regen: 2
  },
  storage: {
    auto_cleanup_days: 7,
    video_folder_size_mb: 68400.0,
    max_storage_mb: 100000.0
  },
  muse_session_valid: true,
  muse_cookie_expiry: '2026-10-02T23:59:00Z',
  gemini_connected: true,
  telegram_connected: true,
  telegram_chat_id: '123456789'
};
