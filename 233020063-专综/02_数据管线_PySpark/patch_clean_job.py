#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""clean_job.py 扩充改造：兼容多源新字段、增强楼层解析、投影写入新列。"""
import sys
from pathlib import Path

TARGET = Path("/home/lenovo/housing-pipeline/clean_job.py")
s = TARGET.read_text(encoding="utf-8")
orig = s

REPLACES = [
    # 1) 兼容旧批次缺失的新字段
    ('    for c in ["favorite_count", "view_count", "floor", "orientation",\n'
     '              "biz_circle", "community", "layout", "title", "image_url",\n'
     '              "detail_url", "source"]:',
     '    for c in ["favorite_count", "view_count", "floor", "orientation",\n'
     '              "biz_circle", "community", "layout", "title", "image_url",\n'
     '              "detail_url", "source", "build_year", "crawl_date", "batch",\n'
     '              "source_platform", "date_source"]:'),
    # 2) 楼层解析同时兼容链家「高楼层」与房天下「高层/底层」
    ('                      F.when(F.col("floor").contains("高楼层"), "高")\n'
     '                       .when(F.col("floor").contains("中楼层"), "中")\n'
     '                       .when(F.col("floor").contains("低楼层"), "低")\n'
     '                       .otherwise("中"))',
     '                      F.when(F.col("floor").contains("高楼层") | F.col("floor").contains("高层"), "高")\n'
     '                       .when(F.col("floor").contains("中楼层") | F.col("floor").contains("中层"), "中")\n'
     '                       .when(F.col("floor").contains("低楼层") | F.col("floor").contains("低层")\n'
     '                             | F.col("floor").contains("底层"), "低")\n'
     '                       .otherwise("中"))'),
    # 3) 目标列投影带入多源/多期字段
    ('        F.col("favorite_num").alias("favorite_count"),\n'
     '        F.col("view_num").alias("view_count"),\n'
     '        F.lit(BATCH).alias("etl_batch"))',
     '        F.col("favorite_num").alias("favorite_count"),\n'
     '        F.col("view_num").alias("view_count"),\n'
     '        F.lit(BATCH).alias("etl_batch"),\n'
     '        F.col("build_year"), F.col("crawl_date"), F.col("batch"),\n'
     '        F.col("source_platform"), F.col("date_source"))'),
]

failed = []
for old, new in REPLACES:
    if old not in s:
        failed.append(old.splitlines()[0][:70])
    else:
        s = s.replace(old, new, 1)
if failed:
    print("PATCH_FAILED:")
    for x in failed:
        print("  -", x)
    sys.exit(2)
if s == orig:
    print("PATCH_FAILED 文件未变化")
    sys.exit(3)
TARGET.write_text(s, encoding="utf-8")
print("PATCH_OK clean_job.py 共 %d 处替换" % len(REPLACES))
