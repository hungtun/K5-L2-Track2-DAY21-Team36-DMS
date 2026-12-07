# Bonus Day 21 · DMS — Team 36 (`day21-g01`)

Nhóm triển khai **2 hướng bonus** (đúng giới hạn tối đa 2 hướng theo `STUDENT_LAB.md` §8), cả hai đều là **checker chỉ đọc (read-only)** tuân thủ tuyệt đối giao diện `dms_lab.student_extensions.protocol.Extension`, phát rule tiền tố `X_`, **không bao giờ tự sửa nhãn**, không chỉnh sửa mã nguồn gốc trong `dms_lab/`:

1. **Hướng A — Geometry (`submission.bonus.geometry_checker`):** Kiểm tra tính hợp lệ hình học của 50 điểm mốc khuôn mặt với ngưỡng **chuẩn hóa theo tỉ lệ mặt `S`** (bất biến co giãn, tịnh tiến, xoay; không báo nhầm mắt nhắm/môi khép).
2. **Hướng C — Eye signal (`submission.bonus.eye_signal_checker`):** Tính **EAR** 6 điểm theo đúng ánh xạ `config/skeleton50.yaml` (chặn điểm không `visible` và mẫu số suy biến → `None`) và **PERCLOS proxy (P80)** có cổng `coverage ≥ 80%` (tách rõ cảnh báo cửa sổ ngắn `< 60 s`).

---

## 1. Cấu trúc tệp

```text
submission/bonus/
├── README.md                  # Báo cáo nguyên lý, thực nghiệm, phân tích FP/FN & hạn chế
├── __init__.py
├── geometry_checker.py        # Hướng A — Extension chỉ đọc (3 luật X_GEOM_*)
├── eye_signal_checker.py      # Hướng C — Extension chỉ đọc (5 luật X_EYE_*)
├── test_bonus.py              # 26 unit & CLI integration test (valid + invalid, T06–T08, T18–T19)
├── run_experiments.py         # Script thực nghiệm đối chứng, sensitivity sweep & chạy CLI trên fixture/demo
└── results/
    ├── experiment_metrics.json
    ├── fixtures_clean_option_{a_geometry,c_eye_signal}/
    ├── fixtures_corrupt_option_{a_geometry,c_eye_signal}/
    ├── demo_offline_before_option_{a_geometry,c_eye_signal}/
    └── demo_offline_after_option_{a_geometry,c_eye_signal}/
```

---

## 2. Tài liệu kỹ thuật tham khảo

1. **de Berg, M., Cheong, O., van Kreveld, M., & Overmars, M. (2008).** *Computational Geometry: Algorithms and Applications* (3rd ed.), Springer — Ch. 2: kiểm tra giao cắt thực sự (*proper segment intersection*) bằng tích có hướng 2D có dấu (*orientation predicate*) và phép kiểm điểm nằm trong đa giác (*ray casting*).
2. **Soukupová, T., & Čech, J. (2016).** *Real-Time Eye Blink Detection using Facial Landmarks.* CVWW 2016. https://cmp.felk.cvut.cz/ftp/articles/cech/Soukupova-CVWW-2016.pdf — định nghĩa Eye Aspect Ratio (EAR) 6 điểm và giới hạn biến thiên giữa các cá thể.
3. **PERCLOS Review (2023).** *PERCLOS and ocular indicators of driver drowsiness.* PMC10108649. https://pmc.ncbi.nlm.nih.gov/articles/PMC10108649/ — định nghĩa P80 (tỉ lệ thời gian mí mắt che ≥ 80%), yêu cầu `coverage` và cửa sổ trượt chuẩn ≥ 60 s (không được suy diễn từ clip 16 s).
4. **Liu, Y. et al. (2020).** *A New Dataset and Boundary-Attention Semantic Segmentation for Face Parsing (LaPa).* AAAI 2020 — chuẩn hóa sai số theo khoảng cách hai khoé mắt ngoài (*inter-ocular distance*, `p14–p26`).

---

## 3. Lệnh tái lập (chạy từ thư mục gốc repo)

```bash
# 1. Chạy 26 unit + CLI integration test (cả valid & invalid)
python -m pytest submission/bonus/test_bonus.py -v

# 2. Chạy lại toàn bộ thực nghiệm đối chứng + sensitivity sweep + public/demo CLI runs
python submission/bonus/run_experiments.py

# 3. Chạy trực tiếp qua CLI chính thức trên dữ liệu đã chuẩn hóa của nhóm (sau khi có work/after)
python -m dms_lab.student_extensions.run \
    --module submission.bonus.geometry_checker \
    --input submission/normalized \
    --out reports/bonus_a_group

python -m dms_lab.student_extensions.run \
    --module submission.bonus.eye_signal_checker \
    --input submission/normalized \
    --out reports/bonus_c_group
```

---

## 4. Nguyên lý & Danh sách luật

### 4.1 Hướng A — Geometry (`team36_geometry_checker`)

**Chuẩn hóa tỉ lệ mặt `S` (không dùng ngưỡng pixel cứng):**
1. Ưu tiên 1: khoảng cách hai khoé mắt ngoài `S = ||p14 − p26||` (*inter-ocular distance*, khớp chuẩn mục §4.4).
2. Dự phòng 1 (khi `p14` hoặc `p26` bị `outside`): `S = 0,35 × diag(face_box)` từ `faces.csv`.
3. Dự phòng 2: `S = 0,65 × diag(landmark_bbox)`.

| Rule ID | Mức độ | Nguyên lý toán học | Xử lý ca hợp lệ / Tính bất biến |
|---|---|---|---|
| `X_GEOM_EDGE_CROSSING` | `error` | Xét mọi cặp cạnh **không kề nhau** `(a,b)` và `(c,d)` trong 4 cụm khép kín (`mattrai`, `matphai`, `moingoai`, `moitrong`). Tính 4 tích có hướng `o_k = cross2d(...)`. Chỉ báo **giao cắt thực sự** khi `(o1 > ε ∧ o2 < −ε) ∨ (o1 < −ε ∧ o2 > ε)` **VÀ** tương tự cho `(o3, o4)`, với `ε = 10⁻⁶ × S²`. | **Mắt nhắm / môi khép (T06):** đỉnh trùng nhau hoặc cạnh đồng tuyến có `|o| ≤ ε` → **KHÔNG báo nhầm**. Vì `cross2d` tỉ lệ theo `k²` và `ε` tỉ lệ theo `k²`, phép kiểm **bất biến chính xác** với co giãn, tịnh tiến và xoay! |
| `X_GEOM_INNER_OUTSIDE_OUTER` | `error` | Khi đủ 12 điểm `moingoai` không `outside`, với mỗi điểm `p` thuộc `moitrong` (`42..49`): tính khoảng cách ngắn nhất `d` tới biên đa giác `moingoai`. Nếu `d > 0,015 × S` **VÀ** ray-casting `point_in_polygon(p, moingoai) == False` → báo lỗi (T08). | Điểm chạm đúng viền môi mỏng (`d ≈ 0`) hoặc lệch nhỏ trong `1,5% × S` không bị báo nhầm; tỉ số `d / S` bất biến theo phép đồng dạng 2D. |
| `X_GEOM_ORDER_REVERSAL` | `review` | (a) Kiểm tra đảo trái/phải gương (`mean_x(mattrai) > mean_x(matphai) + 0,02×S`, tương tự lông mày — bắt lỗi nhầm trái/phải giải phẫu vs theo ảnh). (b) Dựng hệ trục cục bộ theo đầu `u = normalize(p26 − p14)`, `v = (−u_y, u_x)` và kiểm tính đơn điệu chuỗi điểm (`0→4`, `5→9`, `10→13`, cung trên/dưới mắt & môi) với ngưỡng lùi `0,03×S` (`visible`) / `0,06×S` (`occluded`). | Tự động thích nghi khi tài xế nghiêng đầu (`±25°`); bắt được cả lỗi đảo ID trên **môi khép phẳng** (`p43 ↔ p44`) và **chuỗi hở** (`p1 ↔ p2`, `p11 ↔ p12`) nơi không có cạnh cắt nhau. Để mức `review` vì góc quay cực đại có thể nén hình chiếu. |

### 4.2 Hướng C — Eye signal (`team36_eye_signal_checker`)

**EAR 6 điểm (đọc trực tiếp từ `ctx.cfg.skeleton_raw["ear"]`):**
- Mắt trái: `EAR_L = (||p15 − p21|| + ||p17 − p19||) / (2 × ||p14 − p18||)`
- Mắt phải: `EAR_R = (||p23 − p29|| + ||p25 − p27||) / (2 × ||p22 − p26||)`
- **Cổng hợp lệ (T18):** Nếu **bất kỳ** điểm nào trong 6 điểm bị thiếu, không hữu hạn (`NaN`/`inf`), có `visibility ≠ "visible"` (`occluded`/`outside`), **HOẶC** `denom ≤ max(10⁻⁶, 0,03 × face_box_diag)` → trả về **`value = None`** kèm `reason`.

**PERCLOS proxy P80 (tính từ `states.csv` theo clip):**
- `valid_frames`: các frame có `visible_track == "1"` và `eye ∈ {"open", "half", "closed"}`.
- `coverage = valid_frames / total_frames`.
- **Cổng `coverage` (T19):** Nếu `valid_frames == 0` hoặc `coverage < 0,80` → trả về **`status = "insufficient"`, `perclos_proxy = None`**.
- **Cảnh báo cửa sổ ngắn:** Mọi clip có `duration_s < 60 s` (lab = **16 s**) gắn cờ `is_short_window = True` — chỉ là **proxy trên đoạn ngắn**, tuyệt đối không diễn giải như PERCLOS 60 s hay tiêu chuẩn Euro NCAP.

| Rule ID | Mức độ | Điều kiện phát cờ |
|---|---|---|
| `X_EYE_EAR_INVALID` | `review` | Cả 6 điểm mắt đều ghi `visible` nhưng khoảng cách 2 khoé mắt bị suy biến (`small_denom`). *(Không bắn cờ giả khi mắt bị `occluded`/`outside` hợp lệ!)* |
| `X_EYE_EAR_STATE_CONFLICT` | `review` | Ghép `(clip_id, source_frame)` của tài xế: `open` nhưng `EAR ≤ 0,14`; `closed` nhưng `EAR ≥ 0,20`; hoặc `half` ngoài `(0,04; 0,36)` *(có vùng đệm trễ hysteresis `[0,14; 0,20]` giảm báo nhầm)*. |
| `X_EYE_EAR_ASYMMETRY` | `review` | Cả 2 mắt có EAR hợp lệ, cùng gán `open` (hoặc cùng `closed`), nhưng `|EAR_L − EAR_R| ≥ 0,12` và lệch tương đối `≥ 50%` (gợi ý bỏ sót nháy 1 mắt / `asymmetric`). |
| `X_EYE_PERCLOS_LOW_COVERAGE` | `review` | `coverage < 80%` → `PERCLOS_proxy = insufficient (None)`. |
| `X_EYE_PERCLOS_EVENT_MISMATCH` | `review` | `coverage ≥ 80%`, `perclos_proxy ≥ 15%`, nhưng clip có **0** sự kiện `eyes_closed` trạng thái `confirmed` (gợi ý kiểm tra event bị bỏ sót / cắt ngắn dưới 16 frame). |

---

## 5. Kết quả thực nghiệm & Đối chứng (`results/experiment_metrics.json`)

> **Tuyên bố trung thực:** Các chỉ số dưới đây chạy trên **benchmark có kiểm soát (không có gold nhóm)**, `fixtures/public/` và `demo/offline/exports/`. Chưa có nhãn thật `day21-g01` cho tới khi nhóm hoàn tất gán nhãn trên CVAT.

### 5.1 Hướng A — Geometry (28 ca: 14 hợp lệ, 14 lỗi)

*Đối chứng (Baseline):* Kiểm tra giao cắt **không chặt** (`o1×o2 ≤ 0 ∧ o3×o4 ≤ 0`, không bỏ qua đồng tuyến/chạm đỉnh) + ngưỡng biên **cứng `5,0 px`** cho `moitrong` ngoài `moingoai`.

| Bộ kiểm tra | TP | FP | FN | TN | Precision | Recall | F1 | Thời gian (28 ca) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Proposed (`GeometryChecker`, chuẩn hóa `S`)** | **13** | **1** | **1** | **13** | **0,929** | **0,929** | **0,929** | 5,94 ms |
| Naive Baseline (không chặt + cứng `5 px`) | 14 | 12 | 0 | 2 | 0,538 | 1,000* | 0,700 | 1,88 ms |

*\*Lưu ý phân tích baseline:* Baseline đạt `Recall = 1,000` **giả tạo** vì phép kiểm `≤ 0` báo nhầm `NAIVE_CROSS:moitrong` trên gần như **mọi khuôn mặt có môi khép** (`12/14` ca hợp lệ bị báo lỗi, chỉ còn 2 ca không bị báo là mặt ngáp mở miệng rộng `GA-V06` và mặt đeo khẩu trang `GA-V13`!). Với tỉ lệ `FP = 85,7%` như vậy, reviewer sẽ bị "mù cảnh báo" (*alert fatigue*).

**Sensitivity sweep theo `inner_margin_ratio` (`× S`):**

| `inner_margin_ratio` | TP | FP | FN | TN | Precision | Recall | F1 | Nhận xét |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `0,005` | 14 | 4 | 0 | 10 | 0,778 | 1,000 | 0,875 | Quá gắt: báo nhầm 3 ca môi mỏng chạm viền ở `0,35×/1×/2,8×` |
| `0,010` | 14 | 1 | 0 | 13 | 0,933 | 1,000 | 0,966 | Nhạy cao, vẫn báo nhầm ca `GA-V14` chu môi |
| **`0,015` *(mặc định)*** | **13** | **1** | **1** | **13** | **0,929** | **0,929** | **0,929** | Cân bằng thực tế (~1,9 px ở IOD=126 px, chịu được rung tay nhẹ) |
| `0,025` / `0,040` | 13 | 0 | 1 | 14 | 1,000 | 0,929 | 0,963 | Triệt tiêu FP chu môi nhưng bỏ lọt sai lệch nhỏ `< 2,5% S` |

### 5.2 Hướng C — Eye signal (24 ca: 12 hợp lệ, 12 lỗi)

*Đối chứng (Baseline):* Tính EAR cả trên điểm `occluded`, chỉ kiểm `denom > 10⁻⁹` (không chuẩn hóa theo cỡ mặt), không kiểm `half`/bất đối xứng, và tính PERCLOS **bất chấp `coverage < 80%`**.

| Bộ kiểm tra | TP | FP | FN | TN | Precision | Recall | F1 | Thời gian (24 ca) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Proposed (`EyeSignalChecker`, có cổng gating)** | **11** | **2** | **1** | **10** | **0,846** | **0,917** | **0,880** | 2,31 ms |
| Naive Baseline (không gating visibility/cov) | 4 | 3 | 8 | 9 | 0,571 | 0,333 | 0,421 | 0,86 ms |

**Sensitivity sweep theo cặp ngưỡng hysteresis `(open_min_ear, closed_max_ear)`:**

| `open_min_ear` | `closed_max_ear` | TP | FP | FN | TN | Precision | Recall | F1 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0,10` | `0,24` | 11 | 1 | 1 | 11 | 0,917 | 0,917 | 0,917 |
| `0,12` | `0,22` | 11 | 1 | 1 | 11 | 0,917 | 0,917 | 0,917 |
| **`0,14` *(mặc định)*** | **`0,20` *(mặc định)*** | **11** | **2** | **1** | **10** | **0,846** | **0,917** | **0,880** |
| `0,16` | `0,18` | 12 | 2 | 0 | 10 | 0,857 | 1,000 | 0,923 |
| `0,17` | `0,17` | 12 | 2 | 0 | 10 | 0,857 | 1,000 | 0,923 |

### 5.3 Kết quả chạy CLI chính thức trên dữ liệu có sẵn trong repo

| Bộ dữ liệu | Độ dài | Coverage mắt | PERCLOS proxy | Bonus A flags | Bonus C flags | Ghi chú |
|---|---:|---:|---:|---|---|---|
| `fixtures/public/clean` (`fx01`) | 4,0 s *(120f)* | 91,7% (110/120) | `0,218` *(short proxy)* | **0** | **0** | Có 1 event `eyes_closed` `confirmed` (30..49) → sạch hoàn toàn |
| `fixtures/public/corrupt` (`fx01`) | 4,0 s *(120f)* | 91,7% (110/120) | `0,246` *(short proxy)* | **0** | **`X_EYE_PERCLOS_EVENT_MISMATCH: 1`** | **Bắt trúng lỗi C1** (event bị cắt còn 15f nên 0 `confirmed`)! Frame 20 thiếu `p27` (C6) → `EAR_R = None` an toàn |
| `demo/offline/exports/before` (`demo-vid01`) | 16,0 s *(480f)* | 95,8% (460/480) | `0,237` *(short proxy)* | **0** | **`X_EYE_PERCLOS_EVENT_MISMATCH: 1`** | **Bắt trúng lỗi QC-01** (event bị cắt còn 15f)! |
| `demo/offline/exports/after` (`demo-vid01`) | 16,0 s *(480f)* | 95,8% (460/480) | `0,237` *(short proxy)* | **0** | **0** | Sau khi sửa ranh giới event, cờ tự biến mất! EAR các anchor chuẩn: đóng `0,000`, mở `0,321`, mở to `0,423` |

### 5.4 Kết quả chạy CLI thật trên dữ liệu nhóm `day21-g01` (`submission/normalized/` — lượt `after`, 6/6 ZIP)

Kết quả lưu tại `results/group_g01_after_option_a_geometry/`, `results/group_g01_after_option_c_eye_signal/` và `results/group_g01_after_eye_diagnostics.json`:

| Clip `day21-g01` (`after`) | Độ dài | Coverage mắt | PERCLOS proxy *(16 s — NOT 60 s!)* | Bonus A (`X_GEOM_*`) | Bonus C (`X_EYE_*`) | Ghi chú thực tế |
|---|---:|---:|---:|---|---|---|
| `g01-c1` + `g01-c1r` (`fatigue`) | 16,0 s | 98,3% (472/480) | **`0,0996`** *(giảm từ `0,1146` ở `before`!)* | **`X_GEOM_EDGE_CROSSING: 2`** *(FP sub-pixel — xem 6.1)* | **0** | Sau khi sửa 8 frame `asymmetric` `f140..147` (`eye: closed → unknown`), `PERCLOS proxy` khớp hệt bản `overlap` của D (`47/472 = 0,0996`)! Anchor `f00143` có `EAR_L=0,0039` vs `EAR_R=0,1843` phản ánh đúng nháy 1 mắt |
| `g01-c2` + `g01-c2r` (`distraction`, `simulated_gray`) | 16,0 s | 98,3% (472/480) | **`0,0085`** *(4/472)* | **0** | **0** | 8 frame `outside` (`f118..125`) bị loại đúng khỏi mẫu số; ảnh `g01-c2r` kính râm `occluded` → `EAR = None` (không báo nhầm!) |
| `g01-c3` + `g01-c3r` (`occlusion`) | 16,0 s | 89,0% (427/480) | **`0,0351`** *(15/427)* | **0** | **0** | 53 frame mắt `occluded`/`unknown` bị loại đúng; `coverage = 89,0% ≥ 80%`; cả 3 ảnh LaPa thật (`c1r`, `c2r`, `c3r`) đều `0` flag hình học |

---

## 6. Phân tích False Positive (FP) & False Negative (FN)

### 6.1 False Positives (Báo nhầm trên ca hợp lệ)
- **Phát hiện FP thực tế trên `day21-g01` (`g01-c1_f00024.png` & `g01-c1_f00292.png`, cụm `mattrai` — `X_GEOM_EDGE_CROSSING`):** Khi chạy Bonus A trên nhãn gán tay thật của nhóm (sau khi `A` gộp `group_id ≠ 0`), checker báo giao cắt `(15-16)x(20-21)` và `(16-17)x(19-20)` trên 2 khung hình **mắt nhắm thật (`EAR = 0,0021`)**. Kiểm tra tọa độ gốc cho thấy mi trên (`p15 y=242,45`) và mi dưới (`p21 y=242,37`) chỉ **lệch sub-pixel `0,08 px`** (`~0,0007 × S`, nhỏ hơn dung sai chấm `±5 px` tới **62×**!), nhưng do `|cross2d| ≈ 0,8 px² > ε = 10⁻⁶ × 119,3² = 0,014 px²` nên bị đánh cờ. *Kết luận kỹ thuật:* Phép kiểm exact-collinear `ε = 10⁻⁶ × S²` sạch 100% trên dữ liệu tổng hợp chính xác (`y` bằng nhau tuyệt đối), nhưng trên nhãn gán tay thật cần nới nhẹ ngưỡng diện tích chuẩn hóa (vd `ε ≈ 10⁻⁴ × S²`) hoặc kiểm tra điều kiện `EAR < 0,03` (mắt nhắm khít) để hạ xuống mức `review` — **chứng minh giá trị của việc đánh giá trên dữ liệu gán tay thật, không chỉ benchmark tổng hợp!**
- **`GA-V14` (Bonus A — `X_GEOM_INNER_OUTSIDE_OUTER`):** Khi chu môi cong mạnh trên đa giác 12 đỉnh thưa (`moingoai`), dây cung nối 2 đỉnh có thể lõm nhẹ khiến `p44` nhô ra `0,0206 × S` (vượt nhẹ `0,015 × S`). *Cách giảm:* Tăng `inner_margin_ratio` lên `0,025` (nếu chấp nhận bỏ lọt sai lệch cực nhỏ) hoặc nội suy spline viền môi.
- **`EC-V08` (Bonus C — `X_EYE_EAR_STATE_CONFLICT`):** Tài xế có mắt hẹp tự nhiên hoặc nheo mắt chống chói (`EAR = 0,13 ≤ 0,14`) nhưng vẫn đang `open`. *Đây là hạn chế kinh điển của ngưỡng EAR cố định giữa các cá thể (Soukupová & Čech 2016).* *Cách giảm:* Chuẩn hóa EAR theo baseline mở mắt riêng của từng tài xế (`EAR / EAR_p90`), hoặc giữ mức `review` để người kiểm chứng.
- **`EC-V12` (Bonus C — `X_EYE_PERCLOS_EVENT_MISMATCH`):** 12 lần chớp mắt nhanh hợp lệ (mỗi lần 7 frame < 16 frame) tạo tổng `84/480 = 17,5%` closed nhưng **đúng luật** vẫn có 0 event `eyes_closed`. Đây là lý do luật được đặt mức **`review`**, không bao giờ tự gán `error` hay tự sinh event!

### 6.2 False Negatives (Bỏ lọt lỗi thật)
- **`GA-D14` (Bonus A — bỏ lọt `X_GEOM_INNER_OUTSIDE_OUTER`):** `p44` nhô ra ngoài `moingoai` chỉ `0,011 × S` (`1,4 px` ở tỉ lệ `1×`), nằm gọn trong dung sai `0,015 × S` dùng để chặn FP môi mỏng/rung tay (đánh đổi trực tiếp giữa Precision và Recall).
- **`EC-D08` (Bonus C — bỏ lọt `X_EYE_EAR_STATE_CONFLICT`):** Nhãn bị gán nhầm `closed` trong khi mắt thực tế mở nhẹ `EAR = 0,18`, rơi vào vùng đệm hysteresis `(0,14; 0,20)`. Thu hẹp vùng đệm xuống `(0,16; 0,18)` bắt được `EC-D08` (`Recall = 1,00`) nhưng làm tăng nguy cơ FP trên người có mắt hẹp.

---

## 7. Hạn chế

1. **Ngưỡng EAR toàn cục không hiệu chỉnh theo cá thể:** Chưa có bước ước lượng `EAR_open` riêng cho từng tài xế (do trong lab mỗi clip chỉ có 3–4 ảnh landmark, không đủ chuỗi landmark liên tục 480 frame).
2. **Ảnh quay nghiêng mạnh (profile yaw, vd ảnh LaPa `c1r`):** Khoảng cách `||p14 − p26||` bị co ngắn do phép chiếu phối cảnh (*foreshortening*), làm nhỏ `S` và có thể nén thứ tự điểm một bên má.
3. **Cửa sổ 16 s không đại diện PERCLOS 60 s:** Mọi giá trị `perclos_proxy` trong bài lab chỉ dùng làm tín hiệu sàng lọc QC nội bộ, **không** dùng để đánh giá mức độ buồn ngủ lâm sàng hay đạt chuẩn Euro NCAP.
4. **Dữ liệu đối chứng là tổng hợp có kiểm soát:** Độ chính xác thật trên người lái trong cabin NIR vẫn cần hiệu chỉnh lại trên tập có nhãn gold thực tế.
