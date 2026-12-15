#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""clean_job.py 追加：兼容并投影 area_source（面积来源标注）。"""
import sys
from pathlib import Path

TARGET = Path("/home/lenovo/housing-pipeline/clean_job.py")
s = TARGET.read_text(encoding="utf-8")
orig = s
REPLACES = [
    ('"source_platform", "date_source"]:',
     '"source_platform", "date_source", "area_source"]:'),
    ('        F.col("source_platform"), F.col("date_source"))',
     '        F.col("source_platform"), F.col("date_source"),\n'
     '        F.col("area_source"))'),
]
failed = []
for old, new in REPLACES:
    if old not in s:
        failed.append(old[:60])
    else:
        s = s.replace(old, new, 1)
if failed or s == orig:
    print("PATCH_FAILED", failed)
    sys.exit(2)
TARGET.write_text(s, encoding="utf-8")
print("PATCH_OK clean_job.py 追加 area_source 共 %d 处" % len(REPLACES))
