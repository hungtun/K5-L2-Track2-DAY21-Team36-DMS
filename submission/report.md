# Báo cáo Day 21 — DMS (Driver Monitoring System)

**Nhóm:** Team36 (repo `K5-L2-Track2-DAY21-Team36-DMS`) · **Gói đề:** `day21-g01` · **Guideline:** `dms-lab-v1.1`

## 1. Phạm vi & dữ liệu

Bài làm gồm pipeline gán nhãn → QC → quyết định xuất xưởng trên gói `day21-g01`:

- **3 clip video** CFR 30 fps × 480 frame (16 s): `g01-c1` (*fatigue*, `synthetic_rgb`),
  `g01-c2` (*distraction*, **`simulated_gray` — mô phỏng, KHÔNG phải camera NIR thật**),
  `g01-c3` (*occlusion*, `synthetic_rgb`).
- **12 ảnh landmark**: 9 ảnh tổng hợp (3/clip, CC0-synthetic, `perm-synth-0001`) + 3 ảnh
  thật LaPa chỉ dùng nội bộ giảng dạy (`lapa-licence-teaching`, không commercial).
- Mỗi clip: 1 task **state** (track `face_state` duy nhất, `driver_id=drv-g01`, thuộc tính
  mắt/mặt + 3 sự kiện `eyes_closed`/`yawn`/`phone`) và 1 task **landmark** (1 box `face` +
  7 cụm skeleton 50 điểm `p0..p49`, chung 1 group).
- **Overlap độc lập:** `g01-c1` được gán 2 lần bởi A (replica gốc) và D (`-r2`), D không
  xem nhãn của A để đo đồng thuận (IAA).

## 2. Kết quả QC: Before → After

| Chỉ số | Before | After |
|---|---|---|
| Tổng flag (blocker/error/review) | 9 (0/6/3) | 6 (0/0/6) |
| Lỗi đã xác nhận theo tầng | 20 frame / 200 điểm / 1 event | 0 / 0 / 0 |
| Tỉ lệ lỗi `A_state_frames` | 20/1432 = **1,4%** | 0/1432 = 0% |
| Tỉ lệ lỗi `A_landmark_points` | 200/600 = **33,3%** | 0/600 = 0% |
| Tỉ lệ lỗi `B_events` | 1/3 = **33,3%** | 0/4 = 0% |

- **Quyết định QC:** Before = **Rework (batch)** (tỉ lệ lỗi >10% ở tầng landmark và
  events); After = **Release** (mọi tầng ≤5%, không còn blocker/error, review hoàn tất).
- 6 flag `review` còn lại đều được reviewer kết luận `false_positive` hoặc `pending`
  hợp lệ (xem `qc/review_log.csv`, `qc/qc_form.csv`) — không phải lỗi nhãn.
- Lưu ý: giảm flag **không đồng nghĩa chứng minh accuracy** — `check` chỉ kiểm tra tính
  nhất quán cấu trúc/luật (`accuracy: not_evaluated`), và quyết định Release chỉ áp dụng
  cho mẫu đã kiểm, không phải claim sản phẩm/Euro NCAP.

## 3. Đồng thuận độc lập (Overlap `c1` vs `c1-r2`)

Nguồn: `qc/agreement.json` (`compare --intersect`, ref = bản after đã phân xử, pred = D `-r2`).

- **States:** 480/480 frame khớp trên mọi trường (`eye_left/right/eye`, `mouth`, `head`,
  `gaze`, `yawn_event`, `eyes_closed_event`, `phone_event`) — `frame_error_rate = 0`,
  hệ số Cohen's κ = 1,0 ở mọi trường có hơn một lớp.
- **Events:** `eyes_closed` TP=2, FP=0, FN=0, **F1 = 1.0**, `boundary_violations = 0`;
  1 sự kiện biên clip ở cả hai bản đều ở trạng thái `pending` nên bị loại khỏi so sánh.
- **Landmarks:** 150/150 điểm trong dung sai (`visible` ≤5 px), `point_error_rate = 0`,
  **NME = 0,0079**, 0 lỗi status (`visible→visible` 150/150).

**Trước khi sửa (`before` vs `overlap`):** 20/480 frame bất đồng (`frame_error_rate = 4,17%`, `eye` κ = `0,947`, `eyes_closed_event` κ = `0,742`), events F1 = `1,0`, landmarks NME = `0,0079` (0/150 lỗi).

**Phân xử bất đồng A ↔ D (E đối chiếu trung lập theo §3, vì E không gán `c1`):** hai đoạn khác biệt trên `g01-c1` được chốt **theo nhãn D** và A đã sửa trên CVAT:

1. **f140–147 — mắt bất đối xứng:** A gán `eye=closed` trong khi `eye_left=closed`, `eye_right=open`. Theo ma trận §4.1, thống nhất `eye=unknown`, `eyes_closed_event=unknown`, `review_reason=asymmetric`, `can_review=true`.
2. **f468–479 — sự kiện chạm biên clip:** đoạn `eye=closed` 12 frame bị cắt ở frame cuối. Thống nhất `eyes_closed_event=true`, `review_reason=partial_event`, `can_review=true` — trạng thái `pending`, không tính là positive vì dưới 16 frame.

## 4. Các ca khó (hard cases)

- **Mắt bất đối xứng / mơ hồ** (f140–147): một mắt closed một mắt open → `eye=unknown`
  thay vì ép về `closed` — tránh lan truyền lỗi vào event.
- **Sự kiện ở biên clip** (f468–479): không đủ 16 frame để kết luận `eyes_closed` →
  `pending` thay vì positive giả.
- **Quên group/metadata landmark** (before): 4 ảnh thiếu `group_id` và `face_uid` →
  lỗi `BAD_GROUP` ở cả ảnh tổng hợp lẫn ảnh LaPa; sửa bằng cách gom 1 face + 7 skeleton
  vào cùng group mỗi ảnh.
- **Bẫy ngưỡng thời lượng:** `g01-c1` `yawn` f331–359 đúng 29 frame và `g01-c2` `phone` f267–295 đúng 29 frame (`< 30f` → `false`); `g01-c3` `closed` f15–29 đúng 15 frame (`< 16f` → `false`); `g01-c3` `yawn` f282–311 đúng 30 frame (`≥ 30f` → `true`, tắt ở f312).
- **Che khuất, blur và hướng nhìn:** `g01-c2` tách rõ `phone` ở góc hình nhưng `gaze=road` (f20–30), cúi đầu `gaze=other` (f55–79), `mirror` (f162–180) vs `side` (f211–228), `outside` (f118–125). `g01-c3` giữ `occluded`/`unknown` kèm `review_reason` cho khẩu trang (f70–99, f349–381), blur nặng (f127–135), tay che mắt (f164–177) và kính râm (f217–246).
- **Ảnh thật LaPa bị che:** `c2r` (kính râm → `sunglasses`), `c1r` (quay nghiêng → `pose`, gọng kính → `glasses`), `c3` f170 (tay che → `hand`) giữ `occluded` và tọa độ ước lượng thay vì `outside` khi còn căn cứ đối xứng. `c3r` há miệng rộng, tách rõ `moingoai` và `moitrong`.

## 5. Hạn chế

- **Dữ liệu tổng hợp + `simulated_gray`:** hoạt hình và ảnh mô phỏng không đại diện camera
  NIR cabin thật (phản xạ kính, lóa nắng, nhiễu thấp sáng, đa dạng khuôn mặt).
- **Ảnh LaPa là ảnh web đời thường**, không phải góc camera trong xe, và không có nhãn
  `visible`/`occluded` gốc để đối chiếu.
- **Quy mô nhỏ:** 3 clip × 16 s = 48 s — không đủ dài để diễn giải như PERCLOS 60 s hay
  claim chuẩn Euro NCAP.
- **`check` chỉ đo tính nhất quán, không đo accuracy** so với gold; IAA 2 người chỉ đo độ
  nhất quán — cả hai có thể cùng thiên lệch.
- Schema `dms-lab-v1.1` vẫn là đề xuất chờ duyệt chính thức.
- Minh bạch công cụ: nhóm dùng coding agent hỗ trợ viết script kiểm sạch ZIP/submission và 2 checker Bonus; clip `g01-c3` dùng OpenCV/MediaPipe chạy offline cục bộ để gợi ý khởi đầu, không gửi ảnh ra ngoài. Mọi nhãn, kết quả định lượng và quyết định QC đều được tái lập qua `dms_lab` CLI và thành viên tự kiểm duyệt trên CVAT.

## 6. Bonus chỉ đọc (`submission/bonus/`)

Chi tiết tài liệu tham khảo, công thức, sweep và phân tích FP/FN xem `bonus/README.md`:

- **Hướng A — Geometry (`geometry_checker.py`):** 3 luật `X_GEOM_*` chuẩn hóa theo `S = ||p14 − p26||`, bất biến co giãn/xoay/tịnh tiến, không báo nhầm mắt nhắm và môi khép. Benchmark 28 ca đạt `P=0,929 · R=0,929 · F1=0,929` so với baseline `P=0,538 · F1=0,700`. Trên `day21-g01` `after` phát hiện 2 FP thực tế do rung tay sub-pixel `0,08 px` ở mắt nhắm `c1` f00024 và f00292.
- **Hướng C — Eye signal (`eye_signal_checker.py`):** 5 luật `X_EYE_*` tính EAR 6 điểm đúng `skeleton50.yaml` và PERCLOS proxy có cổng `coverage ≥ 80%`. Benchmark 24 ca đạt `P=0,846 · R=0,917 · F1=0,880` so với baseline `P=0,571 · R=0,333 · F1=0,421`. Bắt trúng lỗi cắt event trên `fixtures/public/corrupt` và `demo/offline/exports/before`. Trên `day21-g01` `after` đạt `0` flag; PERCLOS proxy 16 s (không diễn giải như 60 s): `c1 = 9,96%`, `c2 = 0,85%`, `c3 = 3,51%`.

## 7. Kết luận

Nhóm đã hoàn thành trọn pipeline DMS: gán độc lập 2 replica cho `c1`, vòng QC trước/sau đưa lỗi xác nhận ở cả 3 tầng riêng biệt về `0` (từ `20` frame / `200` điểm / `1` event, không cộng gộp mẫu số) và chốt quyết định **Release** trên mẫu đã kiểm. Các ca khó được xử lý bằng `unknown`/`pending` kèm `review_reason` thay vì đoán mò.
