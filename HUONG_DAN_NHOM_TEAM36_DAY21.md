# Hướng dẫn chi tiết & Kế hoạch làm Lab Day 21 — DMS Annotation & Quality (Team 36 · 5 người)

> **Tài liệu hướng dẫn dành cho Team 36 (đã ẩn danh theo mã `A–E`)** · **Thời lượng chuẩn:** 2,5–3 giờ (sau buổi demo) · **Hạn nộp:** **23:59 ngày làm lab (giờ Việt Nam, UTC+7)** qua **LMS** (nộp link fork GitHub public có tag `day21-submission`).

> [!IMPORTANT]
> **THÔNG TIN ĐÃ XÁC NHẬN & QUY TẮC BẢO MẬT:**
> 1. **Repo nộp bài (Public):** `https://github.com/hungtun/K5-L2-Track2-DAY21-Team36-DMS` (đúng quy ước `K5-<Level>-Track2-DAY21-<TenNhom>-DMS`).
> 2. **Gói đề đã xác nhận:** `day21-g01-package.zip` (`driver_id = drv-g01`, tiền tố task `day21-g01-*`). **Không commit** file gói đề, ảnh, video hay `.env` lên repo public.
> 3. **Ẩn danh repo public:** File này chỉ dùng **mã thành viên `A, B, C, D, E`** (không ghi tên thật, MSSV hay email cá nhân) để an toàn khi đẩy lên GitHub public. Bảng ánh xạ tên thật ↔ mã `A–E` giữ riêng trong nhóm chat nội bộ. Khi chốt nộp bài chỉ dùng `git add -- submission`.

---

## Mục lục

1. [Danh sách vai trò & Mã thành viên](#1-danh-sách-vai-trò--mã-thành-viên)
2. [Tổng quan bài lab & Ý nghĩa tổng thể](#2-tổng-quan-bài-lab--ý-nghĩa-tổng-thể)
3. [Gói dữ liệu `day21-g01-package.zip` gồm những gì?](#3-gói-dữ-liệu-day21-g01-packagezip-gồm-những-gì)
4. [Phân công 5 người & Timeline 3 giờ](#4-phân-công-5-người--timeline-3-giờ)
5. [Hướng dẫn chi tiết & Ý nghĩa từng bước (Bước 0 → Bước 9)](#5-hướng-dẫn-chi-tiết--ý-nghĩa-từng-bước)
   - [Bước 0 · Fork, clone repo & cấu hình Git ẩn email](#bước-0--fork-clone-repo--cấu-hình-git-ẩn-email)
   - [Bước 1 · Cài công cụ, chạy CVAT local & giải nén gói đề](#bước-1--cài-công-cụ-chạy-cvat-local--giải-nén-gói-đề)
   - [Bước 2 · Chạy `prepare` và `preflight --cvat on`](#bước-2--chạy-prepare-và-preflight---cvat-on)
   - [Bước 3 · Tạo task trên CVAT bằng `create-tasks`](#bước-3--tạo-task-trên-cvat-bằng-create-tasks)
   - [Bước 4 · Làm nóng E1–E4 trên CVAT & test `fixtures/public`](#bước-4--làm-nóng-e1e4-trên-cvat--test-fixturespublic)
   - [Bước 5 · Gán nhãn trên CVAT (Guideline v1.1 — 55/100 điểm)](#bước-5--gán-nhãn-trên-cvat-guideline-v11--55100-điểm)
   - [Bước 6 · Export lần 1 (`before`), làm sạch PII trong ZIP, `normalize` & `check`](#bước-6--export-lần-1-before-làm-sạch-pii-trong-zip-normalize--check)
   - [Bước 7 · Review flag, ghi `review_log.csv`, sửa trên CVAT & export `after`](#bước-7--review-flag-ghi-review_logcsv-sửa-trên-cvat--export-after)
   - [Bước 8 · Đo đồng thuận (`overlap`), phân xử & quyết định QC](#bước-8--đo-đồng-thuận-overlap-phân-xử--quyết-định-qc)
   - [Bước 9 · Viết báo cáo, gom `submission/`, kiểm tra & nộp bài](#bước-9--viết-báo-cáo-gom-submission-kiểm-tra--nộp-bài)
6. [Bảng tra cứu nhanh 25 luật QC nền](#6-bảng-tra-cứu-nhanh-25-luật-qc-nền)
7. [Chiến lược tối ưu điểm Rubric (100 + Bonus tối đa 20)](#7-chiến-lược-tối-ưu-điểm-rubric-100--bonus-tối-đa-20)
8. [Xử lý sự cố thường gặp (Troubleshooting)](#8-xử-lý-sự-cố-thường-gặp-troubleshooting)

---

## 1. Danh sách vai trò & Mã thành viên

*(Bảng đối chiếu họ tên / MSSV ↔ mã `A–E` được nhóm trưởng gửi trong kênh chat riêng, không lưu trên repo public.)*

| Mã thành viên | Vai trò chính (Phase 1: 0:15–1:15) | Vai trò phụ (Phase 2: 1:15–3:00) |
|---|---|---|
| **E** *(Nhóm trưởng)* | **Data Engineer / QC Lead / Điều phối**: quản lý fork, hỗ trợ cài đặt, chạy mẫu `fixtures/public`, chuẩn bị script sạch ZIP + template `qc/` & `submission/` + Bonus (`submission/bonus/`) | Gom **14 ZIP** (`before`, `after`, `overlap`), chạy `normalize` / `check` / `compare` / `qc`, kiểm tra an toàn, commit/push & gắn tag `day21-submission`, nộp LMS |
| **A** | **Annotator A (`c1`)**: gán clip `g01-c1` (*fatigue*, `synthetic_rgb`) + 4 ảnh landmark (3 tổng hợp + 1 ảnh thật LaPa *quay nghiêng*) | Sửa flag `c1`, xuất `after`; tham gia phân xử `c1` với D; **Review chéo clip `c2`** + điền `qc_form.csv` phần `c2` |
| **B** | **Annotator B (`c2`)**: gán clip `g01-c2` (*distraction*, `simulated_gray`) + 4 ảnh landmark (3 tổng hợp + 1 ảnh thật LaPa *bị che*) | Sửa flag `c2`, xuất `after`; **Review chéo clip `c3`** + điền `qc_form.csv` phần `c3`; tổng hợp cột bằng chứng trong `qc/review_log.csv` |
| **C** | **Annotator C (`c3`)**: gán clip `g01-c3` (*occlusion*, `synthetic_rgb`) + 4 ảnh landmark (3 tổng hợp + 1 ảnh thật LaPa *biểu cảm mạnh*) | Sửa flag `c3`, xuất `after`; **Phân xử chính (Adjudicator)** bất đồng `c1` giữa A và D *(khách quan vì C không gán c1)* + **Review chéo clip `c1`** + điền `qc_form.csv` phần `c1` |
| **D** | **Annotator Độc lập (`c1-r2`)**: gán **độc lập** clip `g01-c1` + 3 ảnh tổng hợp *(KHÔNG có ảnh LaPa)*. **Tuyệt đối không xem/hỏi nhãn của A** | Xuất 2 ZIP `-r2` (`overlap`); tham gia phân xử `c1`; **Report Lead**: viết `submission/report.md` (1–2 trang) & hoàn thiện `submission/README.md` |

> [!TIP]
> **Tại sao chia vai như vậy lại tối ưu cho nhóm 5 người?**
> - **Không ai ngồi chờ:** 4 người (**A, B, C, D**) gán song song trong 1 giờ; người thứ 5 (**E**) chuẩn bị sẵn toàn bộ pipeline, script dọn PII, template QC/báo cáo và phần Bonus.
> - **Không ai tự chấm bài mình:** Review xoay vòng `A → c2`, `B → c3`, `C → c1`.
> - **Phân xử trung lập:** Khi **A** và **D** bất đồng trên `c1`, **C** làm trọng tài chính vì **C** chưa từng gán `c1` (cùng **E** đối chiếu guideline).
> - **Cân bằng thời gian:** **D** ít hơn 1 ảnh LaPa nên xong gán sớm hơn ~15 phút → có dư thời gian tổng hợp `report.md` chất lượng cao.
> - **Linh hoạt đổi vai:** Nếu máy bạn nào yếu, **không chạy nổi Docker CVAT**, hãy đổi bạn đó sang vai **E** *trước mốc 0:15* (vai E chỉ cần Python + FFmpeg + `dms_lab`, không bắt buộc chạy CVAT).

---

## 2. Tổng quan bài lab & Ý nghĩa tổng thể

Trong thực tế, **DMS (Driver Monitoring System)** là hệ thống AI an toàn trên ô tô phát hiện tài xế buồn ngủ (`eyes_closed`, `yawn`), mất tập trung (`phone`, lệch `gaze`/`head`). Vì liên quan trực tiếp đến **an toàn tính mạng**, mô hình chỉ đáng tin khi **dữ liệu gán nhãn có quy trình kiểm soát chất lượng (Data-Centric AI)** chặt chẽ.

Bài lab mô phỏng **trọn vẹn 1 dây chuyền sản xuất & kiểm định dữ liệu DMS chuẩn công nghiệp**, gồm 4 trụ cột:
1. **Gán nhãn theo hợp đồng schema (`dms-lab-v1.1`):** Video state từng frame, sự kiện theo ngưỡng thời gian thực (FPS/CFR chuẩn xác), và 50 điểm mốc khuôn mặt (7 cụm skeleton).
2. **Đo độ tin cậy giữa người gán (Inter-Annotator Agreement / Overlap):** 2 người gán **độc lập** cùng 1 clip (`c1` và `c1-r2`) để biết guideline có mơ hồ không và người gán có hiểu giống nhau không.
3. **Vòng lặp QC tự động + Con người phán quyết (Before → Review → Fix → After):** Tool tự động chỉ **bắn cờ (flag = đề nghị xem lại)**, **KHÔNG tự sửa nhãn** và **KHÔNG kết luận đúng/sai thay người**. Reviewer mở CVAT xem bằng chứng thật, ghi quyết định, sửa trên CVAT rồi xuất lại.
4. **Quyết định xuất xưởng (`Release / Hold / Rework`) có cơ sở định lượng:** Tính tỉ lệ lỗi **đã xác nhận** riêng cho từng tầng (frame / điểm landmark / sự kiện) — **tuyệt đối không cộng dồn mẫu số**.

```mermaid
flowchart TD
    P0["Gói đề day21-g01-package.zip + Fork public"] --> P1A["Thành viên A: c1 + 4 ảnh"]
    P0 --> P1B["Thành viên B: c2 + 4 ảnh"]
    P0 --> P1C["Thành viên C: c3 + 4 ảnh"]
    P0 --> P1D["Thành viên D: c1-r2 + 3 ảnh (ĐỘC LẬP)"]
    P0 --> P1E["Thành viên E: test fixtures + template + script sạch ZIP"]

    P1A -->|"2 ZIP before"| ZB["E gom 6 ZIP -> exports/before (đã xóa PII)"]
    P1B -->|"2 ZIP before"| ZB
    P1C -->|"2 ZIP before"| ZB

    ZB --> NB["normalize + check -> reports/before"]
    NB --> REV["Review chéo (A->c2, B->c3, C->c1) + qc/review_log.csv"]
    REV --> FIX["A, B, C sửa lỗi thật TRÊN CVAT + Save"]
    FIX -->|"6 ZIP mới"| ZA["E gom 6 ZIP -> exports/after (đã xóa PII)"]
    ZA --> NA["normalize + check -> work/after + reports/after"]

    P1D -->|"2 ZIP -r2"| ZO["E gom 2 ZIP -> exports/overlap (đã xóa PII)"]
    ZO --> NO["normalize -> work/overlap"]

    NA --> CMP["compare --intersect -> qc/agreement.json"]
    NO --> CMP
    CMP --> ADJ["C phân xử bất đồng c1 giữa A & D (cập nhật after nếu A sai)"]
    ADJ --> QC["dms_lab qc -> qc_summary.json + qc_form.csv"]
    QC --> REP["D viết report.md & README.md"]
    REP --> SUB["E gom submission/ -> commit, push, tag day21-submission -> LMS"]
```

---

## 3. Gói dữ liệu `day21-g01-package.zip` gồm những gì?

Khi giải nén ở thư mục gốc repo, gói tạo ra `data/` *(đã nằm trong `.gitignore` — KHÔNG BAO GIỜ commit)*.

- **`driver_id` chung cho cả 3 clip:** `drv-g01`
- **Tổng số frame video:** 3 clip × 480 frames (0..479, 16 giây @ CFR 30 fps, `640×480`) = **1.440 frames**
- **Tổng số ảnh landmark:** 3 clip × (3 ảnh tổng hợp `.png` + 1 ảnh thật LaPa `.jpg`) = **12 ảnh** (= **600 điểm landmark**)
- **Bản overlap (`-r2`):** 1 clip (`g01-c1`, 480 frames) + 3 ảnh tổng hợp (= **150 điểm landmark**, không kèm ảnh thật LaPa)

### Bảng chi tiết từng clip & ảnh trong gói `g01`

| `clip_id` | Người gán | Loại dữ liệu (`modality`) | Kịch bản (`scenario_tags`) | `face_uid` bắt buộc | Các tệp media |
|---|---|---|---|---|---|
| `g01-c1` | **A** *(và **D** bản `-r2`)* | `synthetic_rgb` (640×480, 30 fps) | `fatigue` (buồn ngủ/mệt mỏi) | `g01-c1-drv` | `g01-c1.mp4` + `g01-c1_f00024.png`, `g01-c1_f00143.png`, `g01-c1_f00292.png` |
| `g01-c1r` | **A** *(D không gán)* | `rgb` — ảnh thật **LaPa** (588×588) | `real;lapa;pose` (quay nghiêng) | `g01-c1r-drv` | `g01-c1r_lapa_3955689260_0.jpg` |
| `g01-c2` | **B** | **`simulated_gray`** *(640×480, 30 fps — **KHÔNG gọi là NIR!**)* | `distraction` (mất tập trung) | `g01-c2-drv` | `g01-c2.mp4` + `g01-c2_f00057.png`, `g01-c2_f00179.png`, `g01-c2_f00274.png` |
| `g01-c2r` | **B** | `rgb` — ảnh thật **LaPa** (518×510) | `real;lapa;occlusion` (bị che) | `g01-c2r-drv` | `g01-c2r_lapa_9241149237_0.jpg` |
| `g01-c3` | **C** | `synthetic_rgb` (640×480, 30 fps) | `occlusion` (che khuất) | `g01-c3-drv` | `g01-c3.mp4` + `g01-c3_f00095.png`, `g01-c3_f00170.png`, `g01-c3_f00217.png` |
| `g01-c3r` | **C** | `rgb` — ảnh thật **LaPa** (718×695) | `real;lapa;expression` (há miệng/biểu cảm mạnh) | `g01-c3r-drv` | `g01-c3r_lapa_3499930831_0.jpg` |

### Mặt cần gán trên 3 ảnh thật LaPa *(chỉ gán ĐÚNG 1 mặt!)*

Sau khi giải nén `day21-g01-package.zip` trên máy, **mở file cục bộ `data/README_day21-g01.md`** (mục *Real faces: which face to label*) để xem chính xác tọa độ tâm mặt `(x, y)` và bề rộng mặt ước lượng của từng ảnh (`c1r` cho **A**, `c2r` cho **B**, `c3r` cho **C**). *(Không sao chép bảng tọa độ từ gói đề lên repo public.)*

> **Lưu ý bản quyền & đạo đức dữ liệu:** 3 ảnh LaPa lấy từ dataset công khai *Liu et al., AAAI 2020* (chỉ dùng cho mục đích giảng dạy, phi thương mại — xem `data/ATTRIBUTION.md`). **Cấm** đưa ảnh lên GitHub public, **cấm** gửi ảnh ra dịch vụ web/AI bên ngoài, **cấm** tra nhãn gốc LaPa để chép.

---

## 4. Phân công 5 người & Timeline 3 giờ

> **Chuẩn bị TRƯỚC giờ lab (khuyến nghị):** Mọi người cài sẵn Docker Desktop/Compose, tải image **CVAT Community v2.75.0** *(lần đầu mất 15–30 phút)*, cài Python ≥ 3.10 và FFmpeg.

| Mốc giờ | E (Lead / DE / QC) | A (`c1`) | B (`c2`) | C (`c3`) | D (`c1-r2` + Report) | Mốc kiểm tra (Done khi nào?) |
|---|---|---|---|---|---|---|
| **0:00–0:15**<br>*(15 phút)* | Kiểm tên repo, mời collaborator; chạy `prepare` & `preflight --cvat off`; hỗ trợ 4 bạn fix lỗi môi trường | Clone, venv, `.env`, giải nén gói, `prepare`, `preflight --cvat on`, tạo task `c1`, thử **E1–E4** | Giống A, tạo task **`c2`**, thử **E1–E4** | Giống A, tạo task **`c3`**, thử **E1–E4** | Giống A, tạo task **`c1 --replica 2`**, thử **E1–E4** | Ai cũng có `0 FAIL`, `[PASS] CVAT auth`; dry-run hiện đúng 2 task/người |
| **0:15–1:15**<br>*(60 phút)* | 1) Chạy thử `fixtures/public/corrupt` (hiểu C1–C7)<br>2) Viết sẵn script kiểm & xóa PII trong ZIP<br>3) Sinh `qc/qc_form.csv` (`--form-template`), tạo nháp `qc_input_*.yaml`, `README.md`<br>4) *(Tùy chọn)* Code khung Bonus A hoặc C | Gán video **`g01-c1`** (~30p) + **4 ảnh landmark** (~25p) + ghi chú ca khó (5p). **Save thường xuyên!** | Gán video **`g01-c2`** (~30p) + **4 ảnh landmark** (~25p) + ghi chú ca khó (5p). **Save!** | Gán video **`g01-c3`** (~30p) + **4 ảnh landmark** (~25p) + ghi chú ca khó (5p). **Save!** | Gán **ĐỘC LẬP** video **`g01-c1` (`-r2`)** (~30p) + **3 ảnh tổng hợp** (~20p). *Xong sớm: lập dàn ý `report.md`.* **KHÔNG hỏi/xem nhãn của A!** | A, B, C, D đều đã **Save** nhãn trên CVAT; D có 2 task đuôi `-r2` |
| **1:15–1:35**<br>*(20 phút)* | Gom **6 ZIP `before`** từ A, B, C → chạy script xóa PII → `normalize` & `check` bản gộp → gửi `reports/before/report.html` + `issues.csv` cho nhóm | Export `before`, tự chạy `normalize` + `check` trên máy mình, gửi **2 ZIP** cho E | Export `before`, tự chạy `normalize` + `check` trên máy mình, gửi **2 ZIP** cho E | Export `before`, tự chạy `normalize` + `check` trên máy mình, gửi **2 ZIP** cho E | Export `--replica 2` ra `exports/overlap`, tự kiểm `normalize` + `check`, gửi **2 ZIP `-r2`** cho E *(E giữ riêng, chưa cho A xem cho đến 2:15)* | `reports/before/` đủ CSV, JSON, HTML; bản gộp **KHÔNG** còn `NOTE not in these exports` |
| **1:35–2:15**<br>*(40 phút)* | Điều phối review; sao chép `issues.csv` → `qc/review_log.csv`; sau khi A, B, C gửi `after`, làm sạch PII & chạy `normalize` + `check` ra `work/after` và `reports/after` | **Review chéo `c2`** (ghi quyết định); **sửa flag thật trên `c1`** ở CVAT → Save → export `exports/after` → gửi **2 ZIP mới** cho E | **Review chéo `c3`** + soát đủ cột `qc/review_log.csv`; **sửa flag thật trên `c2`** → Save → export `exports/after` → gửi **2 ZIP mới** cho E | **Review chéo `c1`** (ghi quyết định); **sửa flag thật trên `c3`** → Save → export `exports/after` → gửi **2 ZIP mới** cho E | Thu thập ghi chú ca khó từ A, B, C; viết phần mô tả dữ liệu, phương pháp & bảng lỗi `before` trong `report.md` | `review_log.csv` có ≥ 3 flag khác nhau đủ `status`, `decision`, `evidence_ref`; `reports/after/` có 0 blocker |
| **2:15–2:35**<br>*(20 phút)* | Chạy `normalize` cho `overlap` + `compare --intersect` → `qc/agreement.json`; chốt `qc_input_before/after.yaml` → chạy `dms_lab qc` → `qc/qc_summary.json` | Họp phân xử `c1` với C & D; *(nếu A sai thì sửa trên CVAT & re-export `c1` `after`)*; điền **`qc_form.csv` phần `c2`, `c2r`** | Điền **`qc_form.csv` phần `c3`, `c3r`**; kiểm lại số liệu confirmed errors theo tầng | **Chủ trì phân xử (Adjudicate) bất đồng `c1`** giữa A và D; điền **`qc_form.csv` phần `c1`, `c1r`** | Họp phân xử `c1` với A & C; ghi bảng bất đồng + cách phân xử + số liệu `agreement.json` + quyết định QC vào `report.md` | Có `agreement.json`, `qc_form.csv` (điền đủ 3×15 + 3×3 = **54 dòng**), `qc_summary.json` |
| **2:35–3:00**<br>*(25 phút)* | Gom toàn bộ vào `submission/`; chạy checklist bảo mật (0 ảnh, 0 `.env`, 0 PII); `commit`, `push`, gắn tag `day21-submission`; kiểm tra trên GitHub; **nộp link LMS** | Soát chéo 2 file ZIP `c1` & mục đóng góp của A | Soát chéo 2 file ZIP `c2` & `qc_form.csv` | Soát chéo 2 file ZIP `c3` & `review_log.csv` | Hoàn thiện **`submission/report.md`** (1–2 trang) & **`submission/README.md`** (lệnh chạy lại, version, bảng đóng góp) | Tag `day21-submission` trỏ đúng commit cuối trên fork public; đã nộp link trên LMS trước 23:59 |

### Danh sách 14 file ZIP cần giao nhận qua kênh riêng của nhóm

- **`exports/before/` (6 ZIP):**
  - `day21-g01-state-g01-c1.zip` & `day21-g01-landmark-g01-c1.zip` *(từ A)*
  - `day21-g01-state-g01-c2.zip` & `day21-g01-landmark-g01-c2.zip` *(từ B)*
  - `day21-g01-state-g01-c3.zip` & `day21-g01-landmark-g01-c3.zip` *(từ C)*
- **`exports/after/` (6 ZIP — tên giống hệt, đặt trong thư mục MỚI, KHÔNG ghi đè `before`):**
  - 2 ZIP của `c1` *(A)*, 2 ZIP của `c2` *(B)*, 2 ZIP của `c3` *(C)*
- **`exports/overlap/` (2 ZIP — đuôi `-r2`):**
  - `day21-g01-state-g01-c1-r2.zip` & `day21-g01-landmark-g01-c1-r2.zip` *(từ D)*

> **Quan trọng:** Không đổi tên bất kỳ file ZIP nào! Tool `normalize` dựa vào tên task/file để đối chiếu `frame_map.csv`; đổi tên sẽ dính blocker `BAD_FRAME_MAP`.

---

## 5. Hướng dẫn chi tiết & Ý nghĩa từng bước

---

### Bước 0 · Fork, clone repo & cấu hình Git ẩn email

- **Ai làm:** **E** kiểm tra fork & mời thành viên; cả 5 người clone & config Git.
- **Ý nghĩa:**
  - Repo nộp bài là **fork public** để giảng viên/coach chấm tự động theo commit của tag `day21-submission`.
  - Cấu hình `user.email` bằng địa chỉ **`noreply` của GitHub** *(xem tại GitHub → Settings → Emails, dạng `<ID>+<username>@users.noreply.github.com`)* giúp bảo vệ email cá nhân không bị lộ vĩnh viễn trong lịch sử Git công khai.

**Lệnh (dùng chung macOS/Linux/Windows PowerShell):**
```sh
git clone https://github.com/hungtun/K5-L2-Track2-DAY21-Team36-DMS.git
cd K5-L2-Track2-DAY21-Team36-DMS

# Cấu hình Git cục bộ (chỉ áp dụng cho repo này)
git config user.name "TEN_HIEN_THI"
git config user.email "EMAIL_NOREPLY_GITHUB"
git remote get-url origin
```
*(Nếu trước đó bạn đã clone theo URL cũ, chạy `git remote set-url origin https://github.com/hungtun/K5-L2-Track2-DAY21-Team36-DMS.git`.)*

---

### Bước 1 · Cài công cụ, chạy CVAT local & giải nén gói đề

- **Ai làm:** Cả 5 người *(E không bắt buộc mở CVAT nếu chỉ gom pipeline, nhưng nên cài đủ Python + FFmpeg)*.
- **Ý nghĩa:**
  - Mỗi annotator chạy **CVAT riêng trên máy mình** để tránh nghẽn server chung, không xung đột phân quyền, và **đảm bảo tính độc lập** giữa A và D.
  - Môi trường ảo `.venv` cô lập phiên bản thư viện (`PyYAML`, `defusedxml`, `numpy`, `opencv-python-headless`, `requests`) để mọi máy cho kết quả `normalize`/`check` giống hệt nhau.
  - File `.env` chứa thông tin xác thực CVAT (`CVAT_TOKEN`) — **đã nằm trong `.gitignore`, tuyệt đối không commit hay chụp ảnh gửi công khai**.

**1A. Kiểm tra công cụ nền:**
```sh
git --version
python3 --version        # Windows dùng: py -3.11 --version  (yêu cầu >= 3.10)
docker compose version   # Windows: cài Docker Desktop + WSL 2
ffmpeg -version
ffprobe -version
```

**1B. Cài & chạy CVAT Community (bản đã kiểm chứng: v2.75.0):**
1. Làm theo hướng dẫn chính thức: https://docs.cvat.ai/docs/administration/community/basics/installation/
2. Mở trình duyệt tại `http://localhost:8080`, đăng nhập tài khoản local.
3. Vào **Settings → Security → Personal Access Token** → tạo token **có quyền ghi (write)** → copy giữ lại ngay.

**1C. Cài Python environment & giải nén `day21-g01-package.zip` (chỉ giải nén 1 lần):**
*(Đặt file `day21-g01-package.zip` ngay tại thư mục gốc repo.)*

- **macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
python -m zipfile -e day21-g01-package.zip .
```

- **Windows PowerShell:**
```powershell
py -3.11 -m venv .venv
$env:Path = "$((Resolve-Path '.venv\Scripts').Path);$env:Path"
python -m pip install -r requirements.txt
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
Expand-Archive -LiteralPath 'day21-g01-package.zip' -DestinationPath '.'
```
> *Lưu ý PowerShell:* Dòng `$env:Path = ...` chỉ có hiệu lực trong cửa sổ PowerShell hiện tại. Mỗi khi mở cửa sổ mới, chạy lại dòng đó từ gốc repo!

**1D. Điền `.env`:**
Mở file `.env`:
```env
CVAT_HOST=http://localhost:8080
CVAT_TOKEN=dan_pat_cua_ban_o_day_khong_them_tien_to
CVAT_USER=
CVAT_PASSWORD=
```
*(Nếu dùng tài khoản/mật khẩu local thay vì PAT: để trống `CVAT_TOKEN`, điền `CVAT_USER` và `CVAT_PASSWORD`.)*

---

### Bước 2 · Chạy `prepare` và `preflight --cvat on`

- **Ai làm:** Cả 5 người *(riêng E nếu không chạy CVAT thì dùng `--cvat off`)*.
- **Ý nghĩa:**
  - `prepare`: kiểm tra **hash SHA-256** đảm bảo video/ảnh không bị hỏng/sửa đổi, và kiểm **CFR 30 fps** bằng `ffprobe` đo khoảng cách PTS **từng frame** (không tin `avg_frame_rate` — vì video VFR sẽ làm sai lệch hoàn toàn ngưỡng 16 frame / 30 frame!). Lệnh này **idempotent** (chạy lại không hỏng dữ liệu, không tải mạng).
  - `preflight`: "kiểm tra tiền bay" chỉ đọc (read-only), xác minh Python, thư viện, FFmpeg, schema `taxonomy.v1.1.yaml` + `skeleton50.yaml`, quyền dữ liệu trong `clips.csv` (`license_id`, `permission_ref`), và kết nối/xác thực CVAT.

```sh
python -m dms_lab prepare --manifest data/manifests/clips.csv --out data/prepared --seed 21
python -m dms_lab preflight --config config/lab.yaml --cvat on
```
**Tiêu chí đạt:** Hiện `0 FAIL` và `[PASS] CVAT auth`. *(E dùng `--cvat off` chỉ cần `0 FAIL`.)*

---

### Bước 3 · Tạo task trên CVAT bằng `create-tasks`

- **Ai làm:** A, B, C, D *(mỗi người chạy **ĐÚNG** lệnh phần việc của mình trên máy mình)*.
- **Ý nghĩa:**
  - Tự động nạp **chính xác** bộ nhãn 50 điểm & thuộc tính từ `config/cvat_*_labels.json` — không bao giờ gõ tay sai tên label hay đảo ID.
  - **Dry-run mặc định:** Luôn chạy không có `--apply` trước để xem trước danh sách task sẽ tạo; chỉ khi đúng mới thêm `--apply`.
  - **An toàn & idempotent:** Chỉ chạm tiền tố `day21-g01*`; chạy lại sẽ tái sử dụng task cũ (kiểm tra khớp media trước khi reuse), không tạo trùng, không bao giờ xóa task. ID task được ghi vào `data/manifests/tasks.json` trên máy bạn.

| Thành viên | Lệnh Dry-run (chạy trước) | Lệnh Apply (chạy sau) | 2 Task được tạo trên CVAT |
|---|---|---|---|
| **A** | `python -m dms_lab create-tasks --clips c1` | `python -m dms_lab create-tasks --clips c1 --apply` | `day21-g01-state-g01-c1` (480f)<br>`day21-g01-landmark-g01-c1` (**4 ảnh**) |
| **B** | `python -m dms_lab create-tasks --clips c2` | `python -m dms_lab create-tasks --clips c2 --apply` | `day21-g01-state-g01-c2` (480f)<br>`day21-g01-landmark-g01-c2` (**4 ảnh**) |
| **C** | `python -m dms_lab create-tasks --clips c3` | `python -m dms_lab create-tasks --clips c3 --apply` | `day21-g01-state-g01-c3` (480f)<br>`day21-g01-landmark-g01-c3` (**4 ảnh**) |
| **D** | `python -m dms_lab create-tasks --clips c1 --replica 2` | `python -m dms_lab create-tasks --clips c1 --replica 2 --apply` | `day21-g01-state-g01-c1-r2` (480f)<br>`day21-g01-landmark-g01-c1-r2` (**3 ảnh tổng hợp**) |

> *Nếu gặp HTTP 429 hoặc timeout:* CVAT đang giải mã video, đợi 20–30 giây rồi chạy lại từng lệnh một.

---

### Bước 4 · Làm nóng E1–E4 trên CVAT & test `fixtures/public`

- **Ai làm:**
  - **A, B, C, D (10–15 phút):** Làm nhanh **E1–E4** ngay trên CVAT trước khi gán hàng loạt *(E5–E7 làm tự nhiên trong Bước 6–7)*.
  - **E (15 phút, song song):** Chạy pipeline trên `fixtures/public/` để làm quen 7 lỗi mẫu C1–C7.
- **Ý nghĩa:** 15 phút làm nóng giúp phát hiện ngay lỗi thao tác kinh điển (vẽ nhầm thứ tự ID, quên Group, kéo nhầm tọa độ `(0,0)` thay vì đặt `outside`, quên đặt `end+1 = false`) — **tránh mất cả tiếng sửa lại toàn bộ clip**!

**Bài tập E1–E4 cho A, B, C, D:**

| # | Thao tác tự thử | Cách biết mình làm đúng |
|---|---|---|
| **E1** | Vẽ 1 cụm skeleton (ví dụ `moingoai`, 12 điểm) đúng thứ tự `p30 → p41` | Khi nhìn vào label từng điểm trên CVAT, `p30` ở khoé trái ảnh, `p36` ở khoé phải ảnh, không đảo chiều |
| **E2** | Vẽ box `face` + gộp cùng skeleton vào **1 group** *(chọn chế độ Group / phím `G` → click từng object → bấm `G` lần nữa để chốt)* | Cả `face` và 7 cụm có **cùng màu/cùng `group_id` ≠ 0** |
| **E3** | Đặt 1 điểm trạng thái **`outside`**, 1 điểm **`occluded`**, điền **`visibility_reason`** cho cụm | Điểm `outside` khi export → `normalize` sẽ ra tọa độ rỗng (null), **không phải `(0,0)`** |
| **E4** | Trên track `face_state`, đi tới frame bất kỳ không phải keyframe, đổi 1 thuộc tính; thử bật `true` ở `start`, `false` ở `end+1` | CVAT tự sinh keyframe mới tại frame đó; các frame trước không bị đổi ngược |

**Bài tập `fixtures/public/` cho E (để luyện đọc report trước khi review nhóm):**
```bash
python -m dms_lab normalize --input fixtures/public/corrupt --manifest fixtures/public/manifest --out work/fx_corrupt
python -m dms_lab check --input work/fx_corrupt --out reports/fx_corrupt
```
Mở `reports/fx_corrupt/report.html` bằng trình duyệt và đối chiếu với `fixtures/README.md` (7 lỗi mẫu: **C1** `EVENT_DURATION` 15f + `EVENT_STATE_CONFLICT`, **C2** `EYE_AGGREGATE_MISMATCH`, **C3** `unknown` có lý do = hợp lệ/0 flag, **C4** `UNKNOWN_NO_REASON`, **C5** `INVALID_COORD` NaN, **C6** `MISSING_POINT_ID`, **C7** `OUTSIDE_REASON` + `VISIBILITY_MIN`).

---

### Bước 5 · Gán nhãn trên CVAT (Guideline v1.1 — 55/100 điểm)

> **Lưu ý vàng:** Bấm **Save (`Ctrl+S` / `Cmd+S`) mỗi 5 phút!** Đừng để sập tab trình duyệt mất công gán. Trong lúc gán, **mỗi người ghi nhanh ra nháp 2–4 ca khó** (clip, số frame/tên ảnh, tại sao khó, mình chọn nhãn gì) để gửi cho **D** viết `report.md`!

#### 5A. Gán Video State (`face_state` — 480 frames: `0..479`)

- **Ý nghĩa:** Gán trạng thái theo **từng frame** bằng **1 Track duy nhất** (khác Shape!) để giữ liên tục danh tính tài xế theo thời gian. CVAT dùng cơ chế **keyframe forward-hold**: bạn chỉ cần chỉnh ở những frame mà trạng thái **thay đổi**, CVAT tự giữ giá trị đó cho các frame tiếp theo cho tới keyframe mới.
- **Thao tác:**
  1. Ở **frame 0**, chọn Draw new rectangle → Label `face_state` → chọn chế độ **Track** (KHÔNG chọn Shape!) → vẽ box quanh mặt tài xế.
  2. Điền thuộc tính **cố định** (không đổi cả clip):
     - `role` = `driver`
     - `driver_id` = `drv-g01`
  3. Đặt đầy đủ **tất cả** thuộc tính thay đổi ngay ở frame 0 *(vì mặc định của mọi ô là `unknown` — chưa gán **KHÔNG** có nghĩa là `false`!)*.
  4. Dùng phím `F` (frame sau) / `D` (frame trước) / `V` / `C` (nhảy nhiều frame) để rà cả 480 frames. Mỗi khi trạng thái đổi, cập nhật thuộc tính ngay tại frame đổi (CVAT tự tạo keyframe). Cập nhật vị trí box theo mặt tài xế.
  5. **Khi mặt tài xế ra khỏi khung hình:** bấm nút **Outside** (phím `O`) trên thanh đối tượng bên phải ở frame đầu tiên biến mất; khi mặt quay lại, tắt **Outside** và kiểm tra lại toàn bộ thuộc tính ở frame xuất hiện lại! *(Lưu ý kỹ thuật CVAT: keyframe `outside` vẫn mang giá trị cũ bên trong XML, `normalize` sẽ tự ghi `unknown` và không kéo nhãn qua đoạn vắng mặt.)*

**Bảng thuộc tính `face_state`:**

| Thuộc tính | Giá trị hợp lệ | Quy tắc chọn chuẩn |
|---|---|---|
| `eye_left`, `eye_right` | `open`, `half`, `closed`, `occluded`, `unknown` | **Trái / phải THEO ẢNH** (bên trái màn hình là `eye_left`).<br>• `open`: mí che **< 20%**<br>• `half`: mí che **20% đến < 80%**<br>• `closed`: mí che **≥ 80%** |
| `eye` | `open`, `half`, `closed`, `occluded`, `unknown` | Tổng hợp bắt buộc theo **Ma trận 5×5** ngay bên dưới! |
| `mouth` | `closed`, `talk`, `yawn`, `other_open`, `occluded`, `unknown` | **`yawn` phải xem cả đoạn video** (không phải hễ mở miệng là ngáp!). Đeo khẩu trang kín → `occluded` |
| `head` | `front`, `left`, `right`, `down`, `up`, `unknown` | `left` / `right` **theo ảnh** |
| `gaze` | `road`, `mirror`, `cluster`, `side`, `phone`, `other`, `unknown` | **`phone` CHỈ khi thấy rõ đang nhìn điện thoại**. Cúi đầu nhìn đùi (không thấy ĐT) → `other` |
| `review_reason` | `none`, `occlusion`, `blur`, `asymmetric`, `ambiguous_target`, `ambiguous_action`, `partial_event`, `missing_frame`, `other` | **Bắt buộc ≠ `none`** khi có bất kỳ trường nào là `unknown` (hoặc `occluded` cần chú ý / ca bất đối xứng / sự kiện chạm biên) |
| `can_review` | checkbox (`true` / `false`) | **BẮT BUỘC tích `true` mỗi khi `review_reason ≠ none`!** *(Nếu quên sẽ dính flag `REVIEW_FLAG`)* |
| `yawn_event`, `eyes_closed_event`, `phone_event` | `unknown`, `true`, `false` | Xem mục **5B** bên dưới |

**Ma trận gộp `eye` 5×5 (tra trực tiếp — 0 lỗi `EYE_AGGREGATE_MISMATCH`):**
*(Thứ tự ưu tiên từ code `dms_lab/schema.py`: `occluded` thắng → `unknown` thắng → giống nhau giữ nguyên → `closed` + `open`/`half` = `unknown` + `asymmetric` → còn lại là `half`.)*

| `eye_left` \ `eye_right` | `open` | `half` | `closed` | `occluded` | `unknown` |
|---|---|---|---|---|---|
| **`open`** | `open` | `half` | **`unknown`** *(+ `asymmetric`)* | `occluded` | `unknown` |
| **`half`** | `half` | `half` | **`unknown`** *(+ `asymmetric`)* | `occluded` | `unknown` |
| **`closed`** | **`unknown`** *(+ `asymmetric`)* | **`unknown`** *(+ `asymmetric`)* | `closed` | `occluded` | `unknown` |
| **`occluded`** | `occluded` | `occluded` | `occluded` | `occluded` | `occluded` |
| **`unknown`** | `unknown` | `unknown` | `unknown` | `occluded` | `unknown` |

> *Ghi nhớ:* Bất cứ ô nào ra **`unknown`** đều phải đặt **`review_reason`** (ví dụ `asymmetric` khi 1 mắt nhắm 1 mắt mở/nửa mở) **VÀ** tích **`can_review = true`**!

---

#### 5B. Gán Video Events (Ngưỡng ở CFR 30 fps)

- **Ý nghĩa:** Trong DMS, chớp mắt bình thường (3–6 frame ≈ 0,1–0,2 s) **không phải** buồn ngủ! Chỉ các đoạn trạng thái **liên tục đạt ngưỡng thời gian** mới là sự kiện cảnh báo.

| Sự kiện (thuộc tính) | Bằng chứng liên tục bắt buộc | Ngưỡng thời gian | Ngưỡng frame @ 30 fps |
|---|---|---|---|
| `eyes_closed_event` | `eye = closed` | **> 0,5 s** *(nghiêm ngặt!)* | **≥ 16 frame** *(15 frame = 0,5 s là CHƯA đủ!)* |
| `yawn_event` | `mouth = yawn` | **≥ 1,0 s** | **≥ 30 frame** |
| `phone_event` | `gaze = phone` | **≥ 1,0 s** | **≥ 30 frame** |

**Công thức đếm & quy tắc đặt keyframe (rất dễ lệch 1 frame!):**
- Độ dài tính **inclusive (gồm cả 2 đầu):** `n = end − start + 1`
- Đặt **`true` tại frame `start`** và đặt **`false` tại frame `end + 1`**!
  - *Ví dụ đúng:* Tài xế nhắm mắt từ frame `150` đến hết frame `165` (`165 − 150 + 1 = 16` frame ≥ 16).
    - Tại frame `150`: `eyes_closed_event = true`
    - Tại frame `166` *(tức `end + 1`, frame đầu tiên mở mắt)*: `eyes_closed_event = false`.
  - *Ví dụ bẫy 15 frame:* Nhắm mắt từ `150` đến hết `164` (`164 − 150 + 1 = 15` frame = 0,5 s → **CHƯA ĐỦ**!).
    - Vẫn gán state `eye = closed` (đúng thực tế), nhưng **`eyes_closed_event = false`**!
- **4 trường hợp đặc biệt phải nhớ:**
  1. **Chớp mắt / mở miệng thoáng qua (ngắn hơn ngưỡng):** State vẫn ghi đúng (`closed`/`yawn`/`phone`), nhưng event = **`false`**.
  2. **Không quan sát được (khẩu trang, kính râm, tay che, `occluded`/`unknown`):** Event tương ứng = **`unknown`** *(+ `review_reason = occlusion` + `can_review = true`)*. **TUYỆT ĐỐI không nối sự kiện bắc cầu qua đoạn `unknown` hoặc `outside`!**
  3. **Chạm biên clip (bắt đầu ở frame `0` hoặc kéo tới hết frame `479`):** Vẫn đặt event = **`true`**. Nếu đoạn bị cắt nên ngắn hơn ngưỡng (vd frame `466..479` = 14 frame), thêm **`review_reason = partial_event`** + **`can_review = true`** → công cụ sẽ ghi trạng thái `pending` (cờ `review`, không tính là positive, không bị coi là lỗi!).
  4. **Chồng lấn:** Event **khác loại** (vd vừa `yawn` vừa `eyes_closed`) **ĐƯỢC** chồng nhau; event **cùng loại** thì **KHÔNG**.

---

#### 5C. Gán Landmark 50 điểm (7 cụm skeleton + 1 box `face`)

- **Ý nghĩa:** 50 điểm theo schema cố định của Bài 3 dùng để tính hình học khuôn mặt (ví dụ chỉ số mở mắt **EAR** từ 6 điểm mắt, góc quay đầu, độ mở miệng). Sai 1 ID hoặc đảo trái/phải làm hỏng hoàn toàn phép tính EAR/hình học phía sau!
- **Quy tắc bất di bất dịch:**
  1. **TRÁI / PHẢI THEO ẢNH** (bên trái màn hình của bạn là `longmaytrai`, `mattrai`, khoé `30`).
  2. **Mỗi ảnh có đúng 8 object được gộp vào CÙNG 1 GROUP** (`group_id ≠ 0`, phím `G`):
     - **1 box `face`**: `role = driver`, `face_uid = <clip_id>-drv` *(ví dụ ảnh synthetic clip 1: `g01-c1-drv`; ảnh thật LaPa clip 1: **`g01-c1r-drv`** — chú ý chữ `r`!)*.
     - **7 cụm skeleton** (tổng đúng 50 điểm `p0..p49`).

**Bảng 7 cụm skeleton & thứ tự đặt điểm:**

| # | Tên cụm | Dải ID | Số điểm | Khép kín? | Thứ tự đặt điểm *(theo ảnh)* | Tối thiểu `visible` |
|---|---|---|---:|:---:|---|---:|
| 1 | `longmaytrai` | `0–4` | 5 | Không | Lông mày trái, **ngoài → trong** (chia đều 0, ¼, ½, ¾, 1) | 3 |
| 2 | `longmayphai` | `5–9` | 5 | Không | Lông mày phải, **trong → ngoài** (chia đều 0, ¼, ½, ¾, 1) | 3 |
| 3 | `songmui` | `10–13` | 4 | Không | Sống mũi, **trên → chóp mũi** (chia đều) | 2 |
| 4 | `mattrai` | `14–21` | 8 | Có | `14` góc ngoài → `15,16,17` mi trên (¼,½,¾) → `18` góc trong → `19,20,21` mi dưới (**¾,½,¼** về lại ngoài) | 4 |
| 5 | `matphai` | `22–29` | 8 | Có | `22` góc trong → `23,24,25` mi trên (¼,½,¾) → `26` góc ngoài → `27,28,29` mi dưới (**¾,½,¼** về lại trong) | 4 |
| 6 | `moingoai` | `30–41` | 12 | Có | `30` khoé trái → `31..35` viền trên (1/6…5/6) → `36` khoé phải → `37..41` viền dưới (**phải → trái**) | 6 |
| 7 | `moitrong` | `42–49` | 8 | Có | `42` khoé trong trái → `43,44,45` viền trong trên (¼,½,¾) → `46` khoé trong phải → `47,48,49` viền trong dưới (**phải → trái**) | 4 |

**Sơ đồ nhanh vị trí 50 điểm *(nhìn thẳng vào màn hình)*:**
```text
   (Trái ảnh)                                      (Phải ảnh)
  0  1  2  3  4                                   5  6  7  8  9
  ───longmaytrai───                           ───longmayphai───
                          10
      15  16  17          11                          23  24  25
   14             18      12                       22             26
      21  20  19          13 (chóp mũi)               29  28  27
      (mattrai)                                       (matphai)

                      31  32  33  34  35
                        43   44   45
                  30 42              46 36
                        49   48   47
                      41  40  39  38  37
                   (moingoai + moitrong)
```

**Trạng thái từng điểm & dung sai chấm (ảnh tổng hợp):**
- **`visible`** *(dung sai ±5 px mỗi trục)*: nhìn thấy rõ vị trí điểm.
- **`occluded`** *(dung sai ±20 px mỗi trục)*: bị che (tay, gọng kính, tóc...) nhưng **còn căn cứ ước lượng** (đường viền, tính đối xứng) → **vẫn kéo điểm vào vị trí ước lượng!**
- **`outside`** *(chỉ chấm trạng thái, không chấm tọa độ)*: nằm ngoài mép ảnh hoặc **mất hoàn toàn căn cứ** (môi dưới khẩu trang kín, mắt sau kính râm đen đặc).
  - **KHÔNG xóa điểm!** **KHÔNG kéo về `(0,0)`!** Điểm phải tồn tại ở trạng thái `outside`.
  - Cụm nào có điểm `outside` → **bắt buộc** đặt thuộc tính **`visibility_reason`** của cụm đó khác `none`!
  - 10 giá trị hợp lệ của `visibility_reason`: `none`, `mask`, `glasses`, `sunglasses`, `hand`, `hair`, `out_of_image`, `blur`, `pose`, `other`.
- **Mắt nhắm / môi khép:** Các cặp điểm mi trên & mi dưới (hoặc môi trong trên & dưới) **trùng vị trí nhau là HỢP LỆ**.
- **Khi cụm có ít điểm `visible` hơn mức tối thiểu (`VISIBILITY_MIN`):**
  - Nếu **cả cụm** đều bị che mất căn cứ → đặt **toàn bộ điểm cụm đó = `outside` + `visibility_reason`** *(khi đó `check` sẽ KHÔNG báo `VISIBILITY_MIN`!)*.
  - Nếu **có căn cứ ước lượng** (để `occluded`) → `check` bắn cờ `review` (`VISIBILITY_MIN`) để Reviewer kiểm tra; nếu hợp lý thì đánh dấu `false_positive` kèm lý do trong `review_log.csv`!

---

#### 5D. Gán 3 ảnh thật LaPa (`g01-c1r`, `g01-c2r`, `g01-c3r` — 2/100 điểm)

- Mỗi task landmark của A, B, C có 1 ảnh `.jpg` là ảnh người thật đời thường (xem **Bảng tọa độ tâm mặt** ở Mục 3 để chọn đúng 1 người nếu ảnh đông người!).
- Gán giống hệt 5C (`role=driver`, `face_uid = g01-c1r-drv` / `g01-c2r-drv` / `g01-c3r-drv`, 7 cụm + 1 face box cùng 1 group).
- **Khác biệt cách chấm:** Trên ảnh LaPa, bộ chấm chỉ chấm **vị trí điểm** so với nhãn gốc LaPa (đúng nếu khoảng cách Euclidean ≤ **8% khoảng cách hai khoé mắt ngoài `p14–p26`**). LaPa không có nhãn visible/occluded nên **điểm để `outside` hoặc thiếu sẽ bị tính là sai vị trí** → hãy cân nhắc kỹ: chỉ để `outside` khi điểm thực sự ngoài ảnh hoặc hoàn toàn vô căn cứ; khi mặt quay nghiêng/bị che nhẹ mà vẫn suy ra được vị trí thì đặt **`occluded`** ở vị trí ước lượng tốt nhất + `visibility_reason` phù hợp!

---

### Bước 6 · Export lần 1 (`before`), làm sạch PII trong ZIP, `normalize` & `check`

- **Ai làm:** A, B, C tự export & tự kiểm phần mình rồi gửi 2 ZIP cho E; D tự export `--replica 2` rồi gửi 2 ZIP cho E; **E** làm sạch PII, gom 6 ZIP `before` và chạy bản gộp.
- **Ý nghĩa:**
  - `export`: tải **annotations-only** (chỉ XML nhãn, **0 byte ảnh/video**) — nhẹ (~vài chục KB), hợp pháp bản quyền LaPa, không bao giờ ghi đè file cũ (nếu file đã tồn tại sẽ báo `FileExistsError`).
  - **Làm sạch PII trong ZIP:** CVAT có thể ghi tên tài khoản & email đăng nhập vào thẻ `<owner>` / `<assignee>` trong `annotations.xml`. Vì fork là **public**, phải xóa trắng thông tin cá nhân **TRƯỚC** khi chạy `normalize` để bản ZIP nộp và hash trong `normalization_report.json` khớp 100%!
  - `normalize`: chuyển XML CVAT thành 5 bảng CSV chuẩn hóa (`states.csv`, `landmarks.csv`, `faces.csv`, `events.csv`, `unknown.csv`) + `normalization_report.json`. Cơ chế **fail-closed**: hễ không map được frame → bắn blocker `BAD_FRAME_MAP` thay vì đoán bừa!
  - `check`: chạy **25 luật QC nền** → sinh `issues.csv`, `summary.json`, `report.html`. Mã thoát: `0` (không có blocker), `2` (có blocker — vẫn ghi report), `1` (lỗi chạy).

**6A. Trên máy của A, B, C (tự export & tự kiểm lần 1):**
```bash
# Đảm bảo ĐÃ BẤM SAVE trên CVAT trước!
python -m dms_lab export --out qc/raw_exports/before
# (Nếu export bằng UI CVAT: chọn "CVAT for video 1.1" cho video, "CVAT for images 1.1" cho landmark, TẮT "Save images", giữ đúng tên task!)
```
**Script Python kiểm tra KHÔNG chứa ảnh & xóa email/tên thật trong `<owner>`/`<assignee>`** *(chạy ở gốc repo; giữ nguyên `qc/raw_exports/` làm bản gốc read-only, ghi bản sạch ra `exports/`)*:
```bash
python -c "
import pathlib, zipfile, xml.etree.ElementTree as ET

src_dir = pathlib.Path('qc/raw_exports/before')
dst_dir = pathlib.Path('exports/before')
dst_dir.mkdir(parents=True, exist_ok=True)
bad_ext = {'.jpg', '.jpeg', '.png', '.bmp', '.webp', '.mp4', '.avi', '.mkv'}

for zp in sorted(src_dir.glob('*.zip')):
    out_zp = dst_dir / zp.name
    with zipfile.ZipFile(zp, 'r') as zin, zipfile.ZipFile(out_zp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            if pathlib.Path(info.filename).suffix.lower() in bad_ext:
                raise RuntimeError(f'NGUY HIEM: {zp.name} chua file media {info.filename}! Hay export annotations-only!')
            data = zin.read(info.filename)
            if info.filename.endswith('.xml'):
                root = ET.fromstring(data)
                for tag in ('owner', 'assignee'):
                    for el in root.iter(tag):
                        for child in el:
                            child.text = ''
                        if el.text and el.text.strip():
                            el.text = ''
                data = ET.tostring(root, encoding='utf-8', xml_declaration=True)
            zout.writestr(info, data)
    print(f'OK sach: {out_zp}')
"
```
*(Thay `before` bằng `after` ở Bước 7, hoặc `overlap` cho D ở Bước 8.)*

Tự kiểm trên máy cá nhân:
```bash
python -m dms_lab normalize --input exports/before --out work/before
# NOTE "not in these exports" cho 2 clip của bạn khác là BÌNH THƯỜNG trên máy cá nhân!
python -m dms_lab check --input work/before --out reports/before
```
→ Mở `reports/before/report.html` *(giữ lại bản này trên máy bạn vì link "open job/frame" trong file này mở thẳng đúng CVAT trên máy bạn!)*.
→ Gửi **2 file ZIP đã làm sạch** trong `exports/before/` cho **E** qua kênh chat riêng.

**6B. Trên máy của D (xuất bản độc lập `-r2`):**
```bash
python -m dms_lab export --replica 2 --out qc/raw_exports/overlap
# Chạy script làm sạch PII phía trên với src_dir='qc/raw_exports/overlap', dst_dir='exports/overlap'
python -m dms_lab normalize --input exports/overlap --out work/overlap
python -m dms_lab check --input work/overlap --out reports/overlap
```
→ Gửi **2 file ZIP `-r2` đã làm sạch** cho **E** *(chưa bàn với A trước khi E chạy `compare`!)*.

**6C. Trên máy của E (gom 6 ZIP `before` & chạy bản gộp):**
Đặt đủ **6 file ZIP** của A, B, C vào `exports/before/` *(chạy lại script kiểm sạch PII một lần nữa để chắc chắn 100% không lọt ảnh/email)*, rồi chạy:
```bash
python -m dms_lab normalize --input exports/before --out work/before
# BẮT BUỘC: KHÔNG ĐƯỢC CÒN dòng NOTE "not in these exports"!
python -m dms_lab check --input work/before --out reports/before
```
→ Gửi `reports/before/report.html` và `reports/before/issues.csv` cho cả nhóm.

**Hiểu đúng 3 mức độ cờ (Severity):**
- **`blocker`**: Dữ liệu/pipeline hỏng (sai mapping, thiếu quyền, thiếu frame export). **Phải sửa đầu tiên**; QC vô nghĩa khi còn blocker.
- **`error`**: Vi phạm quy tắc guideline (gần như chắc lỗi, **vẫn phải mở CVAT xem bằng chứng trước khi sửa**).
- **`review`**: Cần mắt người quyết định (có thể đúng, ví dụ `partial_event` chạm biên clip hoặc `VISIBILITY_MIN` có căn cứ ước lượng — **KHÔNG mặc định là lỗi**!).

---

### Bước 7 · Review flag, ghi `review_log.csv`, sửa trên CVAT & export `after`

- **Ai làm:** Review xoay vòng (**A review `c2`**, **B review `c3`**, **C review `c1`**), B kiểm đủ cột `review_log.csv`, A/B/C tự sửa clip của mình trên CVAT, **E** gom `after` & chạy lại.
- **Ý nghĩa:**
  - Ghi `qc/review_log.csv` **TRƯỚC khi sửa** tạo **dấu vết kiểm toán (audit trail)**: chứng minh nhóm thực sự đã mở CVAT xem bằng chứng, không nhắm mắt sửa cho hết flag.
  - **Sửa nhãn TRÊN CVAT** (cấm sửa tay file CSV/XML export!) để đảm bảo tính **tái lập (reproducibility)**: bất kỳ ai chạy lại `normalize` + `check` từ `exports/after/` đều ra kết quả y hệt.
  - **Không đếm trùng lỗi:** Nếu 1 sự kiện sai ranh giới sinh ra **cả** `EVENT_DURATION` (vd frame 150..164) **lẫn** `EVENT_STATE_CONFLICT` (frame 165..240), sửa ranh giới 1 lần sẽ hết cả hai → chỉ tính là **1 lỗi gốc (`confirmed_errors`)** khi làm QC!

**7A. Tạo `qc/review_log.csv` từ `reports/before/issues.csv`:**
- macOS / Linux:
```bash
mkdir -p qc
cp reports/before/issues.csv qc/review_log.csv
```
- Windows PowerShell:
```powershell
New-Item -ItemType Directory -Force -Path 'qc' | Out-Null
Copy-Item -LiteralPath 'reports/before/issues.csv' -Destination 'qc/review_log.csv'
```

**7B. Cách điền `qc/review_log.csv` (bắt buộc ít nhất 3 flag khác nhau; nếu có nhiều hơn hãy review hết `blocker`/`error` và toàn bộ `review`!):**

| Cột cần điền | Giá trị hợp lệ / Cách ghi |
|---|---|
| `status` | `confirmed` *(lỗi thật, chưa sửa)* · `fixed` *(lỗi thật, đã sửa trên CVAT)* · `false_positive` *(flag sai, nhãn gốc đúng)* · `unresolved` *(chưa đủ căn cứ)* |
| `reviewer` | Mã thành viên review (vd `A`, `B`, `C`, `E`) |
| `decision` | Quyết định ngắn gọn, rõ ràng *(vd: "Sai biên end event: nhắm mắt tới f175 nhưng đặt false ở f165 -> sửa false ở f176")* |
| `evidence_ref` | Bằng chứng cụ thể đã xem *(job/frame, tên ảnh, ID điểm, lý do — vd: `g01-c1 frame 150..175, eye_left/right closed >=80%`)* |

> *Cảnh báo rubric:* Dòng nào thiếu `decision` hoặc `evidence_ref` sẽ **KHÔNG được tính điểm**!
> *Lưu ý link `open job/frame`:* Link trong report gộp của E chỉ trỏ đúng task CVAT trên máy E. Chủ clip A/B/C hãy mở **bản `report.html` tự chạy trên máy mình** (hoặc tìm thẳng theo `clip_id` + số `frame` / tên ảnh trên CVAT của mình).
> *Mẹo nếu lượt `before` của nhóm sạch quá (< 3 flag):* Kiểm tra kỹ xem có ca `review` (`VISIBILITY_MIN`, `EVENT_DURATION` pending, `UNKNOWN_NO_REASON`) nào không, và kiểm tra thật kỹ mọi biên sự kiện + độ chính xác bằng review chéo; ghi đầy đủ mọi flag đã xuất hiện.

**7C. Sửa trên CVAT → Save → Export vào thư mục MỚI `exports/after/`:**
1. A (clip `c1`), B (clip `c2`), C (clip `c3`) mở CVAT, sửa đúng các lỗi thật đã duyệt, bấm **Save (`Ctrl+S`/`Cmd+S`)**.
2. Export vào thư mục mới *(tuyệt đối giữ nguyên `exports/before/`!)*:
```bash
python -m dms_lab export --out qc/raw_exports/after
# Chạy lại script làm sạch PII ở Bước 6A (đổi before -> after) để ra exports/after/
```
3. Gửi **2 file ZIP mới** trong `exports/after/` cho **E**.
4. **E** gom đủ **6 ZIP mới** vào `exports/after/` rồi chạy:
```bash
python -m dms_lab normalize --input exports/after --out work/after
python -m dms_lab check --input work/after --out reports/after
```
*(Cập nhật `status` từ `confirmed` → `fixed` trong `qc/review_log.csv` cho những lỗi đã biến mất ở `reports/after/`!)*

---

### Bước 8 · Đo đồng thuận (`overlap`), phân xử & quyết định QC

- **Ai làm:** **E** chạy `compare` & `qc`; **C** chủ trì phân xử `c1` giữa **A** và **D**; **A, B, C** điền `qc_form.csv` xoay vòng.
- **Ý nghĩa:**
  - `compare --intersect` chỉ so sánh **phần giao chung** giữa `work/after` và `work/overlap` (`g01-c1` 480 frames + 3 ảnh tổng hợp = 150 điểm).
  - **Đồng thuận (Agreement) ≠ Độ chính xác (Accuracy)!** Hai người có thể đạt Kappa = 0,99 nhưng... cùng hiểu sai guideline. Do đó cần bước **Phân xử (Adjudication)** đối chiếu guideline + bằng chứng video/ảnh.
  - **Quyết định QC tách mẫu số theo từng tầng:** Nếu bạn có 1 lỗi event trên 9 event (**11,1% → Rework toàn lô!**) mà cộng dồn mẫu số `1 / (1410 + 600 + 9) = 0,05%` thì bạn sẽ **Release nhầm một bộ dữ liệu an toàn bị hỏng**!

**8A. E chạy chuẩn hóa overlap & đo đồng thuận:**
```bash
python -m dms_lab normalize --input exports/overlap --out work/overlap
python -m dms_lab compare --ref work/after --pred work/overlap --intersect --out qc/agreement.json
```

**Cách đọc các chỉ số trong `qc/agreement.json` (từ `dms_lab/metrics.py`):**
- **`states`**: `agreement` (tỉ lệ trùng khớp), `macro_f1`, `cohen_kappa` (đồng thuận đã trừ yếu tố ngẫu nhiên — thường > 0,8 là rất tốt), `frame_error_rate` (tỉ lệ frame có ít nhất 1 trường khác nhau), `excluded_ref_unknown` (số frame `unknown` tách riêng).
- **`events`**: Ghép cặp 1-1 tối ưu (Hungarian) với **`tIoU ≥ 0,5`**, dung sai biên **`±3 frames`**; cho `tp`, `fp`, `fn`, `f1`, `boundary_violations`, `event_error_rate` *(event `pending` ở biên clip được tách riêng trong `excluded`)*.
- **`landmarks`**: So từng điểm `0..49` trên 3 ảnh chung (`points_expected = 150`); báo `missing`, `status_errors` (khác `visible`/`occluded`/`outside`), `coord_errors` (lệch > ±5 px với `visible`, > ±20 px với `occluded`), và **`nme`** (Normalized Mean Error — sai số Euclidean chuẩn hóa theo **đường chéo box `face`**).

**8B. Phân xử bất đồng `c1` (C chủ trì, A & D trình bày bằng chứng):**
- Mở `qc/agreement.json`, xem các cặp `confusion` (state), `false_positives`/`false_negatives`/`boundary_violations` (event), `errors_per_face` (landmark).
- Với mỗi điểm bất đồng chính (chọn ít nhất 3–5 điểm tiêu biểu ghi vào `report.md`): mở đúng frame/ảnh trên CVAT → đối chiếu guideline §4 → C quyết định nhãn cuối.
- **Nếu sau phân xử phát hiện bản của A (`c1`) bị sai:** A sửa trên CVAT → Save → export lại vào `qc/raw_exports/after_v2` → làm sạch PII → E thay 2 ZIP `c1` trong `exports/after/` và **chạy lại toàn bộ** `normalize`, `check`, `compare --intersect` để mọi con số đồng bộ 100%!

**8C. Tạo `qc/qc_input_before.yaml` & `qc/qc_input_after.yaml`, chạy `dms_lab qc`:**
Lấy **đúng mẫu số `sample_n`** từ mục `units_checked` trong `reports/before/summary.json` và `reports/after/summary.json`:
- `A_state_frames`: `units_checked.state_frames_visible` *(số frame track tài xế hiển thị, ví dụ `1410` — ≤ `1440` nếu có frame `outside`)*
- `A_landmark_points`: `units_checked.landmark_points` *(12 ảnh × 50 điểm = `600`)*
- `B_events`: `units_checked.events` *(hoặc `events_confirmed` — ghi rõ nhất quán trong `report.md`!)*
- `confirmed_errors`: **CHỈ đếm số lỗi THẬT đã được reviewer xác nhận** (KHÔNG đếm `false_positive`, KHÔNG đếm trùng lỗi gốc!).

Ví dụ cấu trúc file `qc/qc_input_before.yaml` *(thay bằng số thật của nhóm!)*:
```yaml
layers:
  - {name: A_state_frames, sample_n: 1410, confirmed_errors: 12}
  - {name: A_landmark_points, sample_n: 600, confirmed_errors: 14}
  - {name: B_events, sample_n: 9, confirmed_errors: 1, critical_unresolved: 0}
permission_ok: true
reference_ok: false       # lượt before: chưa phân xử overlap xong (hoặc true nếu đã có)
guideline_ok: true
coverage_ok: true
review_complete: false    # lượt before: đang bắt đầu review
```
*(Ở `qc/qc_input_after.yaml`, cập nhật `confirmed_errors` còn lại sau khi sửa, `reference_ok: true`, `review_complete: true`! Có thể thêm `systemic: true` cho tầng nào có lỗi hệ thống.)*

Chạy lệnh ra quyết định & sinh phiếu QC mẫu:
```bash
python -m dms_lab qc --input qc/qc_input_after.yaml --before qc/qc_input_before.yaml --out qc/qc_summary.json
python -m dms_lab qc --form-template qc/qc_form.csv
```

**Thứ tự ưu tiên luật quyết định (`dms_lab/qc.py`):**

| Thứ tự | Quyết định | Điều kiện kích hoạt |
|---:|---|---|
| 1 | **Hold** | Thiếu quyền (`permission_ok=false`), thiếu phân xử/reference (`reference_ok=false`), thiếu guideline, còn lỗi nghiêm trọng chưa phân xử (`critical_unresolved > 0`), hoặc tầng có `sample_n = 0` |
| 2 | **Rework (batch)** | Có lỗi hệ thống (`systemic: true`), **HOẶC** có ít nhất 1 tầng có tỉ lệ lỗi **> 10%** |
| 3 | **Rework (partial)** | Có ít nhất 1 tầng có tỉ lệ lỗi trong khoảng **> 5% đến 10%** |
| 4 | **Hold** | Mọi tầng ≤ 5% nhưng `coverage_ok=false` hoặc `review_complete=false` |
| 5 | **Release** | **Mọi tầng đều ≤ 5%**, không có lỗi nghiêm trọng/hệ thống chưa xử lý, đã review & phân xử xong *(kèm lưu ý chỉ đại diện cho mẫu đã kiểm, không phải tuyên bố Euro NCAP!)* |

**8D. Điền phiếu QC `qc/qc_form.csv` (54 dòng = 3 video × 15 mục + 3 ảnh thật × 3 mục `A6–A8`):**
- **C** điền `g01-c1` & `g01-c1r` · **A** điền `g01-c2` & `g01-c2r` · **B** điền `g01-c3` & `g01-c3r`.
- Điền các cột: `sample_id` (`all` hoặc mã frame), `result` (`pass` / `fail` / `n/a` — xem thêm mẫu tại `examples/demo_offline/qc_form.csv`), `issue_id` (nếu có flag liên quan), `evidence`, `reviewer` (mã `A`/`B`/`C`), `reviewed_at` (`YYYY-MM-DD`). Giữ nguyên cột `version`.
- **15 mục trong phiếu QC:**
  - *Tầng A (Frame / Landmark):* `A1` giá trị enum hợp lệ · `A2` ngưỡng mắt (<20% / 20–80% / ≥80%) · `A3` kính/khẩu trang (không đoán mò) · `A4` ghi đúng `modality` (KHÔNG gọi `simulated_gray` là NIR!) · `A5` `can_review` + `review_reason` · `A6` group / 7 cụm / 50 ID / visibility · `A7` vị trí / hình học landmark · `A8` đúng driver + quyền dữ liệu.
  - *Tầng B (Event — chỉ có trên clip video `c1/c2/c3`):* `B1` phạm vi trong clip · `B2` ngưỡng thời lượng (16 / 30f @30fps) · `B3` biên sự kiện (`start` true, `end+1` false, ±3f) · `B4` sót / thừa event · `B5` chồng lấn / trạng thái Save · `B6` xử lý `unknown` / `partial` / `outside` · `B7` nhất quán với export + version.

---

### Bước 9 · Viết báo cáo, gom `submission/`, kiểm tra & nộp bài

- **Ai làm:** **D** hoàn thiện `submission/README.md` và `submission/report.md`; **E** gom file, soát bảo mật, commit/push, gắn tag `day21-submission`, nộp link trên LMS; A/B/C soát chéo.
- **Ý nghĩa:** Một kết quả khoa học/kỹ thuật không tái lập được thì không có giá trị kiểm định. Phần này chiếm **10/100 điểm** rất dễ ăn trọn nếu đầy đủ, trung thực và gọn gàng!

**9A. Cấu trúc thư mục `submission/` chuẩn xác:**
```text
submission/
├── README.md                  # Lệnh chạy lại, số phiên bản, bảng đóng góp (>= 3 thành viên)
├── report.md                  # 1–2 trang: ca khó, số liệu before/after, phân xử, hạn chế
├── manifest/
│   ├── clips.csv              # Bản gốc từ gói nhóm
│   └── frame_map.csv          # Bản gốc từ gói nhóm
├── exports/
│   ├── before/                # Đúng 6 ZIP annotations-only (đã xóa PII)
│   ├── after/                 # Đúng 6 ZIP annotations-only (đã xóa PII)
│   └── overlap/               # Đúng 2 ZIP annotations-only đuôi -r2 (đã xóa PII)
├── normalized/                # Toàn bộ file trong work/after/
│   ├── states.csv
│   ├── landmarks.csv
│   ├── faces.csv
│   ├── events.csv
│   ├── unknown.csv
│   └── normalization_report.json
├── qc/
│   ├── before/                # issues.csv, summary.json, report.html
│   ├── after/                 # issues.csv, summary.json, report.html
│   ├── review_log.csv         # >= 3 flag khác nhau đủ status, decision, evidence_ref
│   ├── agreement.json         # Đầu ra compare --intersect
│   ├── qc_form.csv            # Đủ 54 dòng đã điền
│   └── qc_summary.json        # Đầu ra dms_lab qc (có cả before & after)
└── bonus/                     # (Tùy chọn) Mã, test & kết quả thực nghiệm bonus
```

**9B. Lệnh gom bài (chạy ở gốc repo trên máy E):**
- **macOS / Linux:**
```bash
mkdir -p submission/manifest submission/exports submission/normalized submission/qc
cp data/manifests/{clips.csv,frame_map.csv} submission/manifest/
cp -R exports/{before,after,overlap} submission/exports/
cp -R work/after/. submission/normalized/
cp -R reports/{before,after} submission/qc/
cp qc/{review_log.csv,agreement.json,qc_form.csv,qc_summary.json} submission/qc/
```
- **Windows PowerShell:**
```powershell
New-Item -ItemType Directory -Force -Path 'submission/manifest','submission/exports','submission/normalized','submission/qc' | Out-Null
Copy-Item -LiteralPath 'data/manifests/clips.csv','data/manifests/frame_map.csv' -Destination 'submission/manifest'
Copy-Item -LiteralPath 'exports/before','exports/after','exports/overlap' -Destination 'submission/exports' -Recurse -Force
Copy-Item -Path 'work/after/*' -Destination 'submission/normalized' -Force
Copy-Item -LiteralPath 'reports/before','reports/after' -Destination 'submission/qc' -Recurse -Force
Copy-Item -LiteralPath 'qc/review_log.csv','qc/agreement.json','qc/qc_form.csv','qc/qc_summary.json' -Destination 'submission/qc'
```

**9C. Mẫu sẵn `submission/README.md` (copy & điền số liệu thật):**
````markdown
# Day 21 · DMS Submission — Team 36 (Package `day21-g01`)

## Phiên bản
- **CVAT:** `2.75.0` *(cập nhật nếu máy dùng bản khác)*
- **Toolkit (`dms_lab`):** `1.1.0`
- **Guideline / Schema:** `dms-lab-v1.1` (`bai3-v1+lab-v1.1`)
- **Python:** `3.11.x` *(điền bản thực tế)*

## Lệnh tái lập kết quả (từ gốc repo)
```bash
# Chuẩn hóa & kiểm tra lượt before (6 ZIP)
python -m dms_lab normalize --input submission/exports/before --manifest submission/manifest --out work/repro_before
python -m dms_lab check --input work/repro_before --out reports/repro_before

# Chuẩn hóa & kiểm tra lượt after (6 ZIP)
python -m dms_lab normalize --input submission/exports/after --manifest submission/manifest --out work/repro_after
python -m dms_lab check --input work/repro_after --out reports/repro_after

# Đo đồng thuận độc lập overlap (2 ZIP -r2 trên phần giao c1)
python -m dms_lab normalize --input submission/exports/overlap --manifest submission/manifest --out work/repro_overlap
python -m dms_lab compare --ref work/repro_after --pred work/repro_overlap --intersect --out qc/repro_agreement.json

# Ra quyết định QC trước/sau (tách mẫu số theo tầng)
python -m dms_lab qc --input qc/qc_input_after.yaml --before qc/qc_input_before.yaml --out qc/repro_qc_summary.json
```

## Bảng đóng góp thành viên

| Thành viên | Vai trò | Đóng góp |
|---|---|---|
| A | Annotator `c1` / Co-Reviewer `c2` | Gán clip `g01-c1` và 4 ảnh landmark (`c1` + `c1r`), sửa flag `c1`, tham gia phân xử `c1`, review chéo và điền `qc_form.csv` phần `c2`/`c2r`. |
| B | Annotator `c2` / Co-Reviewer `c3` | Gán clip `g01-c2` và 4 ảnh landmark (`c2` + `c2r`), sửa flag `c2`, review chéo và điền `qc_form.csv` phần `c3`/`c3r`, rà soát `review_log.csv`. |
| C | Annotator `c3` / Lead Adjudicator | Gán clip `g01-c3` và 4 ảnh landmark (`c3` + `c3r`), sửa flag `c3`, chủ trì phân xử bất đồng `c1` giữa A và D, review chéo và điền `qc_form.csv` phần `c1`/`c1r`. |
| D | Annotator độc lập (`c1-r2`) / Report Lead | Gán độc lập clip `g01-c1-r2` và 3 ảnh tổng hợp để đo đồng thuận, tham gia phân xử `c1`, tổng hợp `report.md` và `README.md`. |
| E | Data Engineer / QC Lead | Điều phối quy trình, thử nghiệm `fixtures/public`, làm sạch PII trong 14 ZIP, chạy `normalize`/`check`/`compare`/`qc`, đóng gói và gắn tag nộp bài. |
````

*(Gợi ý tái lập: có thể chép thêm `qc/qc_input_before.yaml` và `qc/qc_input_after.yaml` vào `submission/qc/` rồi trỏ lệnh `dms_lab qc` tới đó để người chấm chạy lại được trọn vẹn 100%.)*

**9D. Dàn ý mẫu `submission/report.md` (1–2 trang — đánh trúng toàn bộ Rubric):**
1. **Tóm tắt phạm vi & dữ liệu:** Gói `day21-g01` (3 clip CFR 30 fps × 480f, 9 ảnh tổng hợp + 3 ảnh thật LaPa), xác nhận `license_id`/`permission_ref`, nhấn mạnh **`g01-c2` là `simulated_gray` (KHÔNG phải NIR thật)**, ảnh LaPa chỉ dùng nội bộ giảng dạy.
2. **Kết quả kiểm tra Before → After:** Bảng so sánh tổng số flag (`blocker`/`error`/`review`), số lỗi gốc đã xác nhận (`confirmed_errors`) và tỉ lệ lỗi **tách riêng từng tầng** (`A_state_frames`, `A_landmark_points`, `B_events`). Nhấn mạnh: *giảm số flag không đồng nghĩa chứng minh accuracy (`accuracy: not_evaluated`)*.
3. **Đồng thuận độc lập (Overlap `c1` vs `c1-r2`) & Phân xử (Adjudication):** Trích bảng số liệu từ `qc/agreement.json` (`cohen_kappa`, `macro_f1`, event `F1` / `boundary_violations`, landmark `NME` / `point_error_rate`). Nêu 3–5 ca bất đồng tiêu biểu giữa A & D, bằng chứng trên frame/ảnh và quyết định phân xử của C.
4. **Phân tích các ca khó (Hard Cases):**
   - Video: chớp mắt gần ngưỡng 15/16 frame, sự kiện chạm biên clip (`partial_event` → `pending`), mắt bất đối xứng (`asymmetric`), đoạn bị che khuất (`unknown` vs `occluded`, không nối event), `gaze=other` vs `phone`.
   - Landmark: ảnh synthetic bị che (khẩu trang/kính râm/tay — `occluded` vs `outside`), 3 ảnh thật LaPa (`c1r` quay nghiêng, `c2r` bị che, `c3r` biểu cảm mạnh).
5. **Quyết định QC & Lý do:** Ghi rõ quyết định `Before` → `After` (`Release / Hold / Rework`), dẫn chiếu ngưỡng ≤5% / 5–10% / >10% theo từng tầng và lý do **không cộng dồn mẫu số**.
6. **Hạn chế (Limitations) — *chiếm 4/10 điểm phần Báo cáo, viết thật sâu!*:**
   - Dữ liệu tổng hợp (hoạt hình) & `simulated_gray` không đại diện đầy đủ cho camera **NIR** cabin thật (phản xạ kính, lóa nắng, nhiễu thấp sáng, đa dạng khuôn mặt).
   - Ảnh LaPa là ảnh web đời thường (không phải góc camera trong xe) và không có nhãn `visible`/`occluded` gốc.
   - Quy mô mẫu nhỏ (3 clip × 16 s = 48 s): clip 16 s **không đủ dài** để diễn giải như chỉ số **PERCLOS 60 s** hay tuyên bố chuẩn **Euro NCAP**.
   - `dms_lab check` chỉ kiểm tra tính nhất quán cấu trúc/luật, **không đo accuracy** so với gold thật; đồng thuận 2 người (IAA) chỉ đo độ nhất quán, không loại trừ khả năng cả 2 cùng thiên lệch.
   - Schema `dms-lab-v1.1` vẫn là đề xuất chờ duyệt chính thức (chưa có đối chứng sản phẩm thực tế).
   - *(Nếu nhóm có dùng AI/coding agent hỗ trợ viết script/bonus: ghi minh bạch phạm vi hỗ trợ và cách nhóm kiểm chứng lại.)*

**9E. Checklist kiểm tra an toàn + Commit, Push & Gắn Tag:**
```sh
# 1. CHỈ add thư mục submission/
git add -- submission

# 2. Kiểm tra danh sách tệp sắp commit!
git diff --cached --name-only
```
**Đối chiếu 6 điều kiện BẮT BUỘC trước khi commit:**
- [ ] **0** file ảnh/video (`.mp4`, `.png`, `.jpg`, `.jpeg`), **0** `day21-g01-package.zip`, **0** `.env`, **0** tên thật/MSSV/email cá nhân trong file nộp!
- [ ] Đủ **14 file ZIP** (`6 before` + `6 after` + `2 overlap` đuôi `-r2`), đã kiểm tra bên trong **chỉ có XML**, không có ảnh, không có email/tên thật trong `<owner>`/`<assignee>`!
- [ ] Chạy thử `normalize` trên `submission/exports/after/` **không còn** `NOTE not in these exports` và `check` trả exit code `0` (**0 blocker**)!
- [ ] `submission/qc/review_log.csv` có **≥ 3 flag khác nhau** đủ `status`, `decision`, `evidence_ref`!
- [ ] `submission/qc/qc_form.csv` điền đủ 54 dòng, `qc_summary.json` có cả `before` & `after`, `agreement.json` chạy với `--intersect`!
- [ ] `submission/README.md` có lệnh chạy lại, version và bảng đóng góp ≥ 3 thành viên (nhóm ghi đủ 5 mã `A–E`)!

```sh
# 3. Commit, push và gắn tag day21-submission
git commit -m "Day 21 submission"
git push
git tag day21-submission
git push origin day21-submission
```
- Mở fork trên GitHub bằng trình duyệt → vào mục **Tags** → xác nhận `day21-submission` trỏ đúng commit vừa push và repo đang ở chế độ **Public**.
- **Nộp link fork public vào mục Day 21 trên LMS trước 23:59!**
- *(Nếu cần sửa & nộp lại trước hạn:)*
```sh
git add -- submission
git commit -m "Day 21 submission (update)"
git push
git tag -f day21-submission
git push --force origin day21-submission
```

---

## 6. Bảng tra cứu nhanh 25 luật QC nền

| `rule_id` | Mức độ | Ý nghĩa ngắn gọn | Cách sửa thường dùng |
|---|---|---|---|
| `BAD_FRAME_MAP` | `blocker` | Không map được export với manifest | Không đổi tên task/ZIP; tạo bằng `create-tasks` |
| `NO_PERMISSION` | `blocker` | `clips.csv` thiếu `license_id`/`permission_ref` | Dùng đúng manifest gốc của gói; báo Coach nếu thiếu |
| `EVENT_RANGE` | `blocker` | Event nằm ngoài clip hoặc đè lên đoạn `outside` | Cắt event về trong đoạn track hiển thị |
| `EXPORT_COVERAGE` | `blocker` | Thiếu đoạn frame của task (thiếu job) | Export cả task bằng `dms_lab export` |
| `SCHEMA_ENUM` | `error` | Giá trị không có trong enum v1.1 / sai tên cụm | Chọn đúng giá trị hợp lệ (xem Mục 5A, 5C) |
| `MISSING_FIELD` | `error` | Thiếu thuộc tính bắt buộc | Điền đủ trên keyframe đầu, Save, export lại |
| `DUPLICATE_POINT_ID` | `error` | Trùng ID điểm trên cùng 1 mặt (2 cụm giống nhau) | Xóa cụm thừa; mỗi mặt đúng 1 bộ 7 cụm |
| `MISSING_POINT_ID` | `error` | Thiếu điểm hoặc thiếu cả cụm skeleton | Vẽ bổ sung; không thấy thì đặt `outside` + lý do |
| `INVALID_COORD` | `error` | Tọa độ rỗng/NaN cho điểm `visible`/`occluded` | Kéo điểm vào ảnh hoặc đổi thành `outside` |
| `BAD_GROUP` | `error` | `face` + 7 cụm không chung group, hoặc gộp 2 mặt | Phím `G` gộp đúng 1 `face` + 7 cụm (`group_id ≠ 0`) |
| `OUT_OF_FRAME_VISIBLE` | `error` | Điểm ngoài ảnh nhưng ghi `visible`/`occluded` | Kéo vào trong ảnh hoặc đặt `outside` (`out_of_image`) |
| `MISSING_DRIVER` | `error` | Thiếu track `face_state` / box `face` `role=driver` | Đặt `role=driver` và `driver_id=drv-g01` |
| `MULTIPLE_DRIVER` | `error` | > 1 track tài xế hiển thị cùng lúc | Xóa track thừa hoặc đổi `role` thành `passenger` |
| `EVENT_DURATION` | `error` *(hoặc `review` nếu `pending`)* | Ngắn hơn ngưỡng (`eyes_closed` < 16f, `yawn`/`phone` < 30f) | Đúng là ngắn → đặt `false`; sai biên → sửa `end+1`; chạm biên clip → giữ `true` + `partial_event` |
| `EVENT_OVERLAP` | `error` | 2 event **cùng loại** của cùng tài xế chồng nhau | Gộp lại hoặc tách đúng ranh giới |
| `EVENT_STATE_CONFLICT` | `error` | Cờ event mâu thuẫn với state từng frame | So state vs event; thường sửa chung với `EVENT_DURATION` (đếm 1 lỗi gốc!) |
| `EYE_AGGREGATE_MISMATCH` | `error` | `eye` không khớp `eye_left`/`eye_right` | Tra lại **Ma trận 5×5** ở Mục 5A |
| `EXPORT_CONFLICT` | `error` | 2 job chồng nhau cho nhãn khác nhau ở cùng frame | Thống nhất nhãn rồi export lại cả task |
| `OUTSIDE_REASON` | `review` | Có điểm `outside` nhưng `visibility_reason=none` | Chọn lý do (`mask`, `sunglasses`, `hand`, `out_of_image`, `pose`...) |
| `VISIBILITY_MIN` | `review` | Số điểm `visible` của cụm < ngưỡng tối thiểu | Có căn cứ ước lượng → giữ `occluded` & ghi `false_positive`; không có → đặt cả cụm `outside` + lý do |
| `EVENT_UNKNOWN` | `review` | Event `true` khi state không thấy, hoặc `unknown` khi thấy rõ | Thấy rõ → `true`/`false`; bị che → `unknown` + `review_reason` |
| `UNKNOWN_NO_REASON` | `review` | Thuộc tính `unknown` nhưng `review_reason=none` | Chọn `review_reason` phù hợp hoặc chọn nhãn rõ ràng |
| `REVIEW_FLAG` | `review` | Có `review_reason ≠ none` nhưng `can_review=false` | Tích `can_review = true` (hoặc bỏ `review_reason`) |
| `DELETED_FRAME` | `review` | Frame bị xóa trên CVAT | Restore frame nếu xóa nhầm, hoặc giải thích trong `review_log` |
| `ADAPTER_WARNING` | `review` | Cảnh báo format khi đọc XML export | Kiểm tra đúng `CVAT for video/images 1.1` annotations-only |

---

## 7. Chiến lược tối ưu điểm Rubric (100 + Bonus tối đa 20)

| Hạng mục | Điểm | Cách ăn trọn điểm & lỗi hay mất điểm oan |
|---|---:|---|
| **Nguồn, metadata, schema, ca khó** | **10** | Giữ nguyên `clips.csv`, `frame_map.csv` gốc; đủ 6/6 ZIP mỗi lượt (0 `not_exported`); không gọi `simulated_gray` là NIR |
| **Landmark** | **30** | Topology/ID/group (10đ): **0 `BAD_GROUP`**, **0 đảo thứ tự ID** (nhớ trái/phải theo ảnh!). Visibility (10đ): phân biệt rõ `occluded` vs `outside`, không quên `visibility_reason`. Vị trí (10đ, gồm 2đ LaPa): zoom kỹ khi chấm mắt/môi (±5 px visible!) |
| **State và event** | **25** | Đừng quên đổi mặc định `unknown` ở frame 0; thuộc lòng ngưỡng **16f** (không phải 15f!) và **30f**; `end+1 = false`; không nối event qua `unknown`/`outside`; khớp 100% ma trận `eye` |
| **QC** | **25** | D giữ độc lập thật sự; có `agreement.json` (`--intersect`) + bằng chứng phân xử (8đ); mẫu số **tách riêng 3 tầng** trước/sau, không đếm trùng lỗi gốc (8đ); `review_log.csv` ≥ 3 flag đủ `status`, `decision`, `evidence_ref` + sửa thật trên CVAT (9đ) |
| **Báo cáo và tái lập** | **10** | Đủ lệnh chạy lại (2đ) + version (2đ) + phân tích **hạn chế sâu sắc** (4đ) + bảng đóng góp ≥ 3 thành viên (2đ) |

### Gợi ý Bonus (+10 công cụ + 10 thực nghiệm = tối đa +20, chọn tối đa 2 hướng)

> **Chỉ làm Bonus khi phần cốt lõi 100 điểm đã chắc chắn (hoặc E rảnh trong khung `0:15–1:15`)!** Không được tự sửa nhãn — checker phải **chỉ đọc**, cài đặt theo giao diện `dms_lab/student_extensions/protocol.py`, `rule_ids` tiền tố `X_`, chạy được bằng:
> ```bash
> python -m dms_lab.student_extensions.run --module <module> --input work/after --out reports/x
> ```

2 hướng **dễ triển khai nhất, có test rõ ràng nhất** cho nhóm 5 người:
1. **Hướng A — Geometry (`X_EDGE_CROSSING`, `X_INNER_OUTSIDE_OUTER`):**
   - Kiểm tra 2 cạnh **không kề nhau** trong cụm kín (`mattrai`, `matphai`, `moingoai`, `moitrong`) có **cắt thực sự (proper intersection)** không (dùng tích có hướng 2D / CCW test).
   - **Bẫy bắt buộc tránh:** Mắt nhắm / môi khép (đỉnh trùng hoặc cạnh đồng tuyến/chạm nhau) **KHÔNG** được báo nhầm!
   - Kiểm tra các điểm `moitrong` (42–49) có nằm ngoài đa giác `moingoai` (30–41) không, dung sai **chuẩn hóa theo khoảng cách hai khoé mắt / đường chéo box `face`** (không fix cứng pixel!).
2. **Hướng C — Eye signal (`X_EAR_CONFLICT`, `X_PERCLOS_LOW_COVERAGE`):**
   - Tính **EAR** theo đúng mapping 6 điểm trong `config/skeleton50.yaml` (`left: corners [14,18], pairs [[15,21],[17,19]]`; `right: corners [22,26], pairs [[23,29],[25,27]]`, trích dẫn *Soukupová & Čech 2016*).
   - Nếu mẫu số (`||p14 - p18||`) = 0 hoặc có điểm không `visible` → trả `None` (không hợp lệ).
   - Tính **PERCLOS proxy** kèm `coverage`: nếu `coverage < 80%` → ghi `"insufficient"`; nhấn mạnh clip 16 s **không phải** PERCLOS 60 s chuẩn!

*(Ngoài ra còn **Hướng B — Temporal** kiểm nhãn nhảy 1–2 frame/drift, **Hướng D — CVAT review queue HTML/FastAPI**, **Hướng E — AI assist MediaPipe local** so thời gian & NME với gán tay.)*
**4 thứ bắt buộc cho mỗi bonus (đặt trong `submission/bonus/`):** (1) ≥ 1 tài liệu kỹ thuật đã đọc, (2) unit test có **cả ca hợp lệ lẫn ca lỗi**, (3) số liệu precision/recall (hoặc thời gian review), (4) phân tích false positive / false negative.

---

## 8. Xử lý sự cố thường gặp (Troubleshooting)

| Vấn đề | Nguyên nhân | Cách khắc phục |
|---|---|---|
| `create-tasks` lỗi **HTTP 429** hoặc timeout | CVAT đang bận xử lý chunk video | Đợi 20–30 giây rồi chạy lại **từng lệnh một** (idempotent, không tạo trùng) |
| `preflight` FAIL ở `CVAT auth` | CVAT chưa lên, sai cổng, hoặc PAT thiếu quyền ghi / copy thừa tiền tố | Mở `http://localhost:8080` kiểm tra; xem lại `.env` (`CVAT_TOKEN` dán trần, không ghi `Token ` ở đầu) |
| `ffmpeg` / `ffprobe` not found | Chưa cài hoặc chưa thêm vào `PATH` | Cài FFmpeg (`brew install ffmpeg` trên macOS; Windows thêm thư mục `bin` vào PATH rồi mở PowerShell mới) |
| Windows PowerShell không nhận `dms_lab` | Mở cửa sổ mới nên mất PATH của `.venv` | Chạy lại `$env:Path = "$((Resolve-Path '.venv\Scripts').Path);$env:Path"` từ gốc repo |
| `export` báo `FileExistsError` | Tool cấm ghi đè export cũ để bảo vệ bằng chứng | Xuất sang thư mục mới (vd `qc/raw_exports/after_v2`) |
| `normalize` bản gộp vẫn báo `NOTE not in these exports` | Thiếu 1 trong 6 ZIP (hoặc chép nhầm 2 bản `c1` thay vì `c2`) | `ls exports/before/` đếm đủ 3 `state` + 3 `landmark` cho `c1`, `c2`, `c3` |
| Export xong mở ra thấy rỗng / nhãn cũ | Quên bấm **Save** trên CVAT trước khi chạy `dms_lab export` | Quay lại CVAT bấm `Ctrl+S` / `Cmd+S`, đợi thông báo saved, export vào thư mục mới |
| ZIP nặng vài MB thay vì vài chục KB | Xuất từ UI CVAT nhưng **quên tắt "Save images"** | Xóa ZIP đó ngay, export lại bằng `python -m dms_lab export` (hoặc tắt hẳn "Save images") |
| Dính blocker `BAD_FRAME_MAP` | Đổi tên task trên CVAT hoặc đổi tên file ZIP | Tạo lại/đổi lại đúng tên `day21-g01-state-g01-cX` / `day21-g01-landmark-g01-cX` rồi export lại |
