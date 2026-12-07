# Day 21 Submission — DMS (K5-L2-Track2-DAY21-Team36-DMS)

Bài nộp Day 21: gán nhãn Driver Monitoring System (state + landmark) trên CVAT,
chuẩn hóa, kiểm tra chất lượng (QC) và quyết định xuất xưởng.

## Môi trường đã dùng

- CVAT: **2.82.1** (self-hosted, Docker)
- `dms_lab`: **1.1.0** (`pyproject.toml`)
- Guideline / Schema: **dms-lab-v1.1** (`bai3-v1+lab-v1.1`)
- Python máy tổng hợp: **3.12.16**, FFmpeg: **8.1**

## Lệnh chạy lại

```bash
# Setup môi trường
python -m venv .venv && .venv/Scripts/activate   # Windows; Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Giải nén gói đề -> data/prepared + data/manifests
# Chuẩn bị media + kiểm tra môi trường
python -m dms_lab prepare --manifest data/manifests/clips.csv --out data/prepared --seed 21
python -m dms_lab preflight --config config/lab.yaml --cvat off
python -m dms_lab preflight --config config/lab.yaml --cvat on

# Tạo task CVAT (mỗi thành viên tạo phần của mình, vd. --clips c1 --replica 2)
python -m dms_lab create-tasks --clips c1 --replica 2 --apply

# Sau khi gán nhãn xong trên CVAT UI:
python -m dms_lab export --replica 2 --out exports/overlap
# làm sạch PII trong ZIP (xóa owner/assignee email-tên thật trong annotations.xml)
python -m dms_lab normalize --input <export_dir> --manifest submission/manifest --out work/<name>
python -m dms_lab check --input work/<name> --out reports/<name>

# Tái lập kết quả đã nộp (chạy từ gốc repo):
python -m dms_lab normalize --input submission/exports/before --manifest submission/manifest --out work/repro_before
python -m dms_lab normalize --input submission/exports/after  --manifest submission/manifest --out work/repro_after
python -m dms_lab normalize --input submission/exports/overlap --manifest submission/manifest --out work/repro_overlap
python -m dms_lab check --input work/repro_before --out reports/repro_before
python -m dms_lab check --input work/repro_after  --out reports/repro_after
python -m dms_lab compare --ref work/repro_after --pred work/repro_overlap --intersect --out qc/repro_agreement.json
python -m dms_lab qc --input submission/qc/qc_input_after.yaml --before submission/qc/qc_input_before.yaml --out qc/repro_qc_summary.json

# Tái lập phần Bonus (chỉ đọc — Hướng A: Geometry & Hướng C: Eye signal):
python -m pytest submission/bonus/test_bonus.py -v
python submission/bonus/run_experiments.py
python -m dms_lab.student_extensions.run --module submission.bonus.geometry_checker --input submission/normalized --out reports/repro_bonus_a
python -m dms_lab.student_extensions.run --module submission.bonus.eye_signal_checker --input submission/normalized --out reports/repro_bonus_c
```

## Cấu trúc nộp bài

Xem `SUBMISSION.md` ở gốc repo. Thư mục `submission/` gồm:

- `manifest/` — `clips.csv`, `frame_map.csv` từ gói nhóm
- `exports/before|after|overlap/` — ZIP annotations-only theo task (14 ZIP);
  `overlap/` chứa 2 ZIP replica độc lập `-r2` của `g01-c1` do annotator D gán riêng
- `normalized/` — đầu ra của `normalize` trên `exports/after`
- `qc/` — `issues.csv` + `report.html` + `summary.json` (before/after), `review_log.csv`,
  `agreement.json`, `qc_form.csv`, `qc_input_*.yaml`, `qc_summary.json`
- `bonus/` — 2 checker chỉ đọc (`geometry_checker.py`, `eye_signal_checker.py`), 26 unit test, script thực nghiệm, kết quả chạy CLI và `bonus/README.md`
- `report.md` — báo cáo 1–2 trang
- `README.md` — file này

## Đóng góp

| Thành viên | Vai trò | Đóng góp |
|---|---|---|
| A | Annotator `c1` / Reviewer `c2` | Gán `g01-c1` và 4 ảnh landmark, sửa 6 lỗi `c1` lên `after`, review chéo `c2`/`c2r` trong `review_log.csv` và `qc_form.csv`. |
| B | Annotator `c2` / Reviewer `c3` | Gán `g01-c2` và 4 ảnh landmark, tinh chỉnh 7 điểm `g01-c2r`, review chéo `c3`/`c3r` trong `review_log.csv` và `qc_form.csv`, tổng hợp ca khó `c2`. |
| C | Annotator `c3` | Gán `g01-c3` và 4 ảnh landmark đạt 0 error ngay từ lượt `before`, xuất `before`/`after`, lập ghi chú bàn giao ca khó `c3`. |
| D | Annotator độc lập `c1-r2` / Report Lead | Gán độc lập `g01-c1-r2` (480 frame + 3 ảnh tổng hợp, dump `07:04 UTC`), xuất 2 ZIP `-r2` (E push hộ tại commit `4543999` khi máy D gặp sự cố phần cứng), viết và push `report.md` và `README.md`. |
| E | Data Engineer / QC Lead / Reviewer `c1` | Điều phối, kiểm sạch 14 ZIP, chạy `normalize`/`check`/`compare`/`qc`, luân phiên review và phân xử trung lập `c1`/`c1r` (không tự gán `c1`, commit `162464d`), xây dựng `submission/bonus/`, đóng gói và gắn tag `day21-submission`. |
