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
| Lỗi đã xác nhận theo tầng | — | 0 ở cả 3 tầng |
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

**Phân xử bất đồng A ↔ D (C chủ trì, E đối chiếu guideline):** đa số frame hai người gán
giống hệt; các ca khác biệt tập trung ở 2 đoạn `g01-c1` và được phân xử **theo nhãn D**:

1. **f140–147 — mắt bất đối xứng:** A gán `eye=closed` trong khi `eye_left=closed`,
   `eye_right=open`. Theo ma trận tổng hợp §4.1, C/D thống nhất `eye=unknown` +
   `review_reason=asymmetric` + `can_review=true` (không đoán trạng thái gộp).
2. **f468–479 — sự kiện chạm biên clip:** đoạn `eye=closed` 12 frame bị cắt ở frame cuối
   (`partial_end`). Thống nhất `eyes_closed_event=true` + `review_reason=partial_event`,
   trạng thái `pending` — tool không tính là positive vì chưa đủ ngưỡng 16 frame.

## 4. Các ca khó (hard cases)

- **Mắt bất đối xứng / mơ hồ** (f140–147): một mắt closed một mắt open → `eye=unknown`
  thay vì ép về `closed` — tránh lan truyền lỗi vào event.
- **Sự kiện ở biên clip** (f468–479): không đủ 16 frame để kết luận `eyes_closed` →
  `pending` thay vì positive giả.
- **Quên group/metadata landmark** (before): 4 ảnh thiếu `group_id` và `face_uid` →
  lỗi `BAD_GROUP` ở cả ảnh tổng hợp lẫn ảnh LaPa; sửa bằng cách gom 1 face + 7 skeleton
  vào cùng group mỗi ảnh.
- **Ảnh thật LaPa bị che:** `c2r` (kính râm → `visibility_reason=sunglasses`), `c1r`
  (quay nghiêng → `pose`), `c3` frame 170 (tay che → `hand`) — giữ `occluded` + tọa độ ước
  lượng thay vì `outside` khi còn căn cứ đối xứng.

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
- Minh bạch: nhóm có dùng coding agent hỗ trợ viết script tiện ích; mọi kết quả định lượng
  đều được tái lập bằng `dms_lab` CLI và kiểm chứng trên CVAT.

## 6. Kết luận

Nhóm đã hoàn thành trọn pipeline DMS: gán nhãn độc lập 2 replica cho `c1` cho thấy
annotator hiểu guideline giống nhau (IAA 100% trên states/events/landmarks sau phân xử),
vòng QC trước/sau loại bỏ toàn bộ lỗi đã xác nhận (221 → 0) và đưa quyết định **Release**
có cơ sở định lượng theo từng tầng. Các ca khó nhất (mắt bất đối xứng, sự kiện biên clip,
ảnh bị che) đều được xử lý bằng `unknown`/`pending` + `review_reason` thay vì đoán mò —
đúng tinh thần Data-Centric AI: chất lượng nhãn đến từ quy trình kiểm soát, không từ
độ chính xác của một cá nhân.
