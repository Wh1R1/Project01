#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
合并多来源、多批次原始采集结果（2026-11-30 改造）
==================================================================
旧版规则：每个城市只取「最新日期」目录 —— 多期采集会覆盖历史，
          无法积累时间维度，也是导师指出的第 2 个问题。
新版规则：
  1) 递归合并所有日期 / 批次目录下的 raw.json、*.json、*.jsonl；
  2) 按 detail_url 全局去重（跨来源、跨期次）；
  3) 再按 (城市, 小区, 户型, 面积, 总价) 做跨源合并，保留字段更全的一条；
  4) 保留每期快照到 _combined/snapshots/<batch>.jsonl，供趋势分析使用；
  5) 生成「按城市 / 来源 / 批次」的数据统计表（导师中期检查要求）。

输出：
  _combined/raw.json                 供 clean_job.py(Spark) 一次性读取
  _combined/snapshots/*.jsonl        每期快照
  _combined/data_source_stats.csv    数据统计表
  _combined/data_source_stats.json   统计表（程序可读）
  _combined/data_source_stats.txt    可读汇总
"""
import os
import json
import shutil
import datetime as dt
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path.home() / "housing-data" / "raw"
OUT_DIR = BASE / "_combined"
OUT = OUT_DIR / "raw.json"
SNAP_DIR = OUT_DIR / "snapshots"

PATTERNS = ("*/*/raw.json", "*/*/*.json", "*/*/*.jsonl",
            "*/*/*/*.json", "*/*/*/*.jsonl")


def score(rec):
    """字段越完整、时间来源越可靠，越优先保留。"""
    s = 0
    for k in ("build_year", "listing_date", "unit_price", "total_price", "area",
              "layout", "orientation", "floor", "title", "image_url"):
        v = rec.get(k)
        if v not in (None, "", 0, "0"):
            s += 1
    if rec.get("date_source") == "detail":
        s += 3
    if rec.get("build_year"):
        s += 2
    return s


def norm(v):
    try:
        return round(float(str(v).replace(",", "").strip()), 2)
    except Exception:
        return str(v).strip()


def collect_files():
    files = set()
    for pat in PATTERNS:
        for f in BASE.glob(pat):
            if not f.is_file():
                continue
            parts = f.relative_to(BASE).parts
            if "_combined" in parts or "snapshots" in parts or "backup" in parts:
                continue
            if f.name.startswith("raw.json.bak"):
                continue
            files.add(f)
    return sorted(files)


def read_all(files):
    records = []
    skipped_sim = 0
    for f in files:
        parts = f.relative_to(BASE).parts
        dir_date = parts[1] if len(parts) > 1 else "unknown"
        try:
            with f.open(encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(rec, dict):
                        continue
                    # 排除 gen_sample.py 早期生成的模拟样本（无详情页 URL、source 为「链家」）
                    # 导师明确要求不得用模拟或扰动数据充当样本
                    if (not str(rec.get("detail_url") or "").strip()
                            or rec.get("source") in ("链家", "模拟", "sample")):
                        skipped_sim += 1
                        continue
                    if not rec.get("city"):
                        rec["city"] = parts[0]
                    if not rec.get("batch"):
                        rec["batch"] = "legacy-" + dir_date
                    if not rec.get("source_platform"):
                        rec["source_platform"] = rec.get("source") or "lianjia"
                    if not rec.get("crawl_date"):
                        rec["crawl_date"] = dir_date
                    records.append(rec)
        except Exception as e:
            print("[combine] 跳过 %s: %s" % (f, str(e)[:80]))
    print("[combine] 已排除模拟/无 URL 记录 %d 条" % skipped_sim)
    return records


def fix_area(records):
    """房天下别墅/独栋卡片未直接给出建筑面积，按平台公开总价与单价反推。
    单价 = 总价(万) * 10000 / 面积(㎡)，反推后仅在合理区间内采用，并标注来源。
    """
    fixed = 0
    for r in records:
        try:
            a = float(str(r.get("area") or "").replace(",", "").strip())
        except Exception:
            a = 0.0
        if 10 <= a <= 1000:
            continue
        try:
            total = float(str(r.get("total_price") or "").replace(",", "").strip())
            unit = float(str(r.get("unit_price") or "").replace(",", "").strip())
        except Exception:
            continue
        if total <= 0 or unit <= 0 or unit > 200000:
            continue
        derived = round(total * 10000.0 / unit, 2)
        if 10 <= derived <= 1000:
            raw_area = str(r.get("area") or "")
            r["area"] = derived
            r["area_raw"] = raw_area
            r["area_source"] = "derived_from_price"
            fixed += 1
        else:
            r["area_source"] = "out_of_range"
    print("[combine] 由总价/单价校正面积 %d 条" % fixed)
    return fixed


def dedup(records):
    by_url = {}
    for rec in records:
        u = (rec.get("detail_url") or "").strip()
        if not u:
            u = "|".join(str(rec.get(k, "")) for k in
                         ("city", "community", "layout", "area", "total_price"))
        old = by_url.get(u)
        if old is None or score(rec) > score(old):
            by_url[u] = rec
    url_dropped = len(records) - len(by_url)

    by_key = {}
    for rec in by_url.values():
        a = norm(rec.get("area"))
        t = norm(rec.get("total_price"))
        community = str(rec.get("community", "")).strip()
        # 字段不完整的记录不参与跨源合并，避免被误判为同一套房
        if not community or not isinstance(a, float) or not isinstance(t, float):
            k = ("unique", str(rec.get("detail_url", "")))
        else:
            k = (str(rec.get("city", "")), community,
                 str(rec.get("layout", "")).strip(), a, t)
        old = by_key.get(k)
        if old is None or score(rec) > score(old):
            by_key[k] = rec
    cross_dropped = len(by_url) - len(by_key)
    return list(by_key.values()), url_dropped, cross_dropped


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SNAP_DIR.mkdir(parents=True, exist_ok=True)

    if OUT.exists():
        bak = OUT_DIR / ("raw.json.bak-" + dt.datetime.now().strftime("%Y%m%d_%H%M%S"))
        shutil.copy2(OUT, bak)
        print("[combine] 旧合并文件已备份 -> %s" % bak.name)

    files = collect_files()
    print("[combine] 发现原始数据文件 %d 个" % len(files))
    records = read_all(files)
    print("[combine] 读入记录 %d 条" % len(records))

    area_fixed = fix_area(records)
    clean, url_dropped, cross_dropped = dedup(records)
    clean.sort(key=lambda r: (str(r.get("city", "")), str(r.get("batch", "")),
                              str(r.get("detail_url", ""))))
    print("[combine] URL 去重丢弃 %d，跨源合并丢弃 %d，最终 %d 条"
          % (url_dropped, cross_dropped, len(clean)))

    with OUT.open("w", encoding="utf-8") as f:
        for rec in clean:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # 每期快照（支撑真实时间维度）
    by_batch = defaultdict(list)
    for rec in clean:
        by_batch[str(rec.get("batch"))].append(rec)
    for batch, rows in sorted(by_batch.items()):
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in batch)
        with (SNAP_DIR / (safe + ".jsonl")).open("w", encoding="utf-8") as f:
            for rec in rows:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # 数据统计表：按城市 / 来源 / 批次
    stat = Counter((str(r.get("city", "")), str(r.get("source_platform", "")),
                    str(r.get("batch", ""))) for r in clean)
    city_stat = Counter(str(r.get("city", "")) for r in clean)
    src_stat = Counter(str(r.get("source_platform", "")) for r in clean)
    batch_stat = Counter(str(r.get("batch", "")) for r in clean)
    with_detail = sum(1 for r in clean if r.get("date_source") == "detail")
    with_year = sum(1 for r in clean if r.get("build_year"))

    csv_path = OUT_DIR / "data_source_stats.csv"
    with csv_path.open("w", encoding="utf-8") as f:
        f.write("city,source_platform,batch,records\n")
        for (city, src, batch), n in sorted(stat.items()):
            f.write("%s,%s,%s,%d\n" % (city, src, batch, n))
    with (OUT_DIR / "data_source_stats.json").open("w", encoding="utf-8") as f:
        json.dump({
            "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
            "total_records": len(clean),
            "city_count": len(city_stat),
            "by_city": dict(city_stat),
            "by_source": dict(src_stat),
            "by_batch": dict(batch_stat),
            "with_real_listing_date": with_detail,
            "with_build_year": with_year,
            "area_derived_from_price": area_fixed,
            "by_city_source_batch": [
                {"city": c, "source_platform": s, "batch": b, "records": n}
                for (c, s, b), n in sorted(stat.items())],
        }, f, ensure_ascii=False, indent=2)

    lines = ["数据统计表（生成于 %s）" % dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             "总记录 %d 条 / 城市 %d 个 / 批次 %d 期 / 来源 %d 个"
             % (len(clean), len(city_stat), len(batch_stat), len(src_stat)),
             "真实挂牌日期 %d 条，含建成年代 %d 条，面积由价格校正 %d 条"
             % (with_detail, with_year, area_fixed), "",
             "按来源： " + "，".join("%s=%d" % kv for kv in src_stat.most_common()),
             "按批次： " + "，".join("%s=%d" % kv for kv in batch_stat.most_common()),
             "", "按城市（前 20）："]
    for city, n in city_stat.most_common(20):
        lines.append("  %-8s %5d" % (city, n))
    txt = "\n".join(lines) + "\n"
    with (OUT_DIR / "data_source_stats.txt").open("w", encoding="utf-8") as f:
        f.write(txt)
    print(txt)
    print("[combine] 已写出 %s（%d 行）" % (OUT, len(clean)))


if __name__ == "__main__":
    main()
