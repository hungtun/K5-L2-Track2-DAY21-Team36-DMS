# Day 21 Submission — DMS (K5-L2-Track2-DAY21-Team36-DMS)

Bài nộp Day 21: gán nhãn Driver Monitoring System (state + landmark) trên CVAT,
chuẩn hóa, kiểm tra chất lượng (QC) và quyết định xuất xưởng.

## Môi trường đã dùng

- CVAT server: **2.82.1** (self-hosted, Docker)
- `dms_lab` toolkit: bản trong repo này (xem `pyproject.toml`)
- Guideline: **dms-lab-v1.1**

## Lệnh chạy lại

```bash
# Setup môi trường
python -m venv .venv && .venv/Scripts/activate   # Windows; Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Giải nén gói đề -> data/prepared + data/manifests
# Chuẩn bị media + kiểm tra môi trường
python -m dms_lab prepare
python -m dms_lab preflight --cvat off
python -m dms_lab preflight --cvat on   # cần CVAT_TOKEN trong .env

# Tạo task CVAT (mỗi thành viên tạo phần của mình, vd. --clips c1 --replica 2)
python -m dms_lab create-tasks --clips c1 --replica 2 --apply

# Sau khi gán nhãn xong trên CVAT UI:
python -m dms_lab export --replica 2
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
```

## Cấu trúc nộp bài

Xem `SUBMISSION.md` ở gốc repo. Thư mục `submission/` gồm:

- `manifest/` — `clips.csv`, `frame_map.csv` từ gói nhóm
- `exports/before|after|overlap/` — ZIP annotations-only theo task (14 ZIP);
  `overlap/` chứa 2 ZIP replica độc lập `-r2` của `g01-c1` do annotator D gán riêng
- `normalized/` — đầu ra của `normalize` trên `exports/after`
- `qc/` — `issues.csv` + `report.html` + `summary.json` (before/after), `review_log.csv`,
  `agreement.json`, `qc_form.csv`, `qc_input_*.yaml`, `qc_summary.json`
- `report.md` — báo cáo 1–2 trang
- `README.md` — file này

## Đóng góp

| Thành viên | Vai trò | Đóng góp |
|---|---|---|
| A | Annotator `c1` / Co-Reviewer `c2` | Gán clip `g01-c1` và 4 ảnh landmark, sửa flag `c1`, tham gia phân xử `c1`, review chéo `c2`/`c2r`, điền `qc_form.csv`. |
| B | Annotator `c2` / Co-Reviewer `c3` | Gán clip `g01-c2` và 4 ảnh landmark, sửa flag `c2`, review chéo `c3`/`c3r`, rà soát `review_log.csv`. |
| C | Annotator `c3` / Lead Adjudicator | Gán clip `g01-c3` và 4 ảnh landmark, sửa flag `c3`, chủ trì phân xử bất đồng `c1` giữa A và D, review chéo `c1`/`c1r`. |
| D | Annotator độc lập (`c1-r2`) / Report Lead | Gán độc lập `g01-c1-r2` (480 frame state + 3 ảnh landmark), xuất 2 ZIP `-r2`, tham gia phân xử `c1`, viết `report.md` và `README.md`. |
| E | Data Engineer / QC Lead | Điều phối quy trình, làm sạch PII trong 14 ZIP, chạy `normalize`/`check`/`compare`/`qc`, đóng gói và gắn tag nộp bài. |
