/**
 * DANH SÁCH SẢN PHẨM VIETSOFT AI — NGUỒN SỰ THẬT DUY NHẤT (Single Source of Truth)
 * Phiên bản: 3.1 · Ngày: 18/08/2026
 */
(function(window) {
  "use strict";

  var VIETSOFT_PRODUCTS = [
    {
      code: "ngan-studio",
      name: "NGÂN STUDIO",
      category: "Sản Xuất Video AI",
      categoryEn: "AI Video Production Studio",
      slogan: "Xưởng dựng video AI tự động — 7 bước khép kín, 5 luồng render song song.",
      sloganEn: "Automated 7-step AI video studio with 5 parallel render streams.",
      color: "#E8B54B",
      status: "dang_ban",
      url: "san-pham/ngan-studio.html",
      image: "assets/anh/san-pham/ngan-studio-dao-dien.png",
      specs: {
        streams: 5,
        voices: 15,
        speed: "Nhanh gấp 20 lần",
        speedEn: "20x Faster Production",
        pipeline: "7 Bước Tự Động",
        pipelineEn: "7-Step Pipeline"
      },
      benefits: [
        { vi: "Render 5 luồng song song, 30+ video/ngày", en: "5 parallel render streams, 30+ videos daily" },
        { vi: "Nhân vật đồng nhất 97% qua Character Bible", en: "97% Character Bible face & outfit continuity" },
        { vi: "Bộ 5 công cụ AI + Né quét bản quyền đa nền tảng", en: "5-in-1 AI Suite + Anti-flagging protection" }
      ],
      priceFrom: 199000,
      priceLifetime: 5999000,
      plans: [
        { code: "trial3", name: "Dùng thử 3 ngày", nameEn: "3-Day Free Trial", days: 3, price: 0, best: false },
        { code: "1month", name: "1 Tháng", nameEn: "1 Month", days: 30, price: 199000, best: false },
        { code: "3months", name: "3 Tháng", nameEn: "3 Months", days: 90, price: 499000, was: 597000, best: false },
        { code: "6months", name: "6 Tháng", nameEn: "6 Months", days: 180, price: 999000, was: 1194000, best: false },
        { code: "1year", name: "1 Năm", nameEn: "1 Year", days: 365, price: 1999000, was: 2388000, best: true },
        { code: "lifetime", name: "Vĩnh Viễn", nameEn: "Lifetime", days: 36500, price: 5999000, best: false }
      ]
    },
    {
      code: "thu-ky-ai",
      name: "THƯ KÝ AI",
      category: "Trợ Lý Văn Phòng & Họp",
      categoryEn: "Executive Meeting Assistant",
      slogan: "Ghi âm, tách người nói và soạn biên bản họp Word chuẩn Nghị định trong 5-10 phút.",
      sloganEn: "Audio recording, speaker diarization, and automated Decree-compliant Word minutes.",
      color: "#4FD1D9",
      status: "dang_ban",
      url: "san-pham/thu-ky-ai.html",
      image: "assets/anh/san-pham/thu-ky-ai-dashboard.png",
      specs: {
        accuracy: "98% Tách người nói",
        accuracyEn: "98% Diarization Accuracy",
        templates: "4 Mẫu Word Chuẩn",
        templatesEn: "4 Word Templates",
        security: "100% Local First (Offline)",
        securityEn: "100% Local First (Offline)"
      },
      benefits: [
        { vi: "Ghi âm micro + hệ thống Zoom / Teams / Google Meet", en: "Records mic + Zoom / Teams / Meet system audio" },
        { vi: "Tách người nói Diarization & đổi tên thật 1-click", en: "Automatic speaker diarization with 1-click real naming" },
        { vi: "Bảo mật Local First tuyệt đối, chạy Offline với Whisper.cpp", en: "Local First security, runs 100% offline via Whisper.cpp" }
      ],
      priceFrom: 99000,
      priceLifetime: 2999000,
      plans: [
        { code: "thuky_trial3", name: "Dùng thử 3 ngày", nameEn: "3-Day Free Trial", days: 3, price: 0, best: false },
        { code: "thuky_1month", name: "1 Tháng", nameEn: "1 Month", days: 30, price: 99000, best: false },
        { code: "thuky_3months", name: "3 Tháng", nameEn: "3 Months", days: 90, price: 299000, was: 297000, best: false },
        { code: "thuky_6months", name: "6 Tháng", nameEn: "6 Months", days: 180, price: 499000, was: 594000, best: false },
        { code: "thuky_1year", name: "1 Năm", nameEn: "1 Year", days: 365, price: 999000, was: 1188000, best: true },
        { code: "thuky_lifetime", name: "Vĩnh Viễn", nameEn: "Lifetime", days: 36500, price: 2999000, best: false }
      ]
    },
    {
      code: "combo",
      name: "COMBO TRỌN BỘ VIETSOFT AI",
      category: "Gói Tiết Kiệm Đa Năng",
      categoryEn: "All-in-One Power Bundle",
      slogan: "Sở hữu trọn bộ cả NGÂN STUDIO và THƯ KÝ AI trên 1 tài khoản với chiết khấu >25%.",
      sloganEn: "Get full access to both NGÂN STUDIO and THƯ KÝ AI on one unified account with >25% discount.",
      color: "#E8B54B",
      status: "dang_ban",
      url: "bang-gia.html",
      benefits: [
        { vi: "Bản quyền đầy đủ cả 2 phần mềm trên 1 tài khoản", en: "Full licenses for both applications on 1 unified account" },
        { vi: "Toàn bộ tính năng AI nâng cao + Bot Telegram điều khiển", en: "All advanced AI modules + Telegram Bot remote control" },
        { vi: "Tiết kiệm hơn 25% so với mua lẻ từng phần mềm", en: "Save over 25% compared to purchasing individually" }
      ],
      priceFrom: 249000,
      priceLifetime: 7499000,
      plans: [
        { code: "combo_1month", name: "Combo 1 Tháng", nameEn: "1-Month Bundle", days: 30, price: 249000, was: 298000, best: false },
        { code: "combo_6months", name: "Combo 6 Tháng", nameEn: "6-Month Bundle", days: 180, price: 1299000, was: 1498000, best: false },
        { code: "combo_1year", name: "Combo 1 Năm", nameEn: "1-Year Bundle", days: 365, price: 2499000, was: 2998000, best: true },
        { code: "combo_lifetime", name: "Combo Vĩnh Viễn", nameEn: "Lifetime Bundle", days: 36500, price: 7499000, was: 8998000, best: false }
      ]
    }
  ];

  window.VIETSOFT_PRODUCTS = VIETSOFT_PRODUCTS;
})(typeof window !== "undefined" ? window : globalThis);
