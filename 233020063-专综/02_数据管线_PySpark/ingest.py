#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
【降级备用 · 非主链路】纯 Python 多城市数据管线
==================================================================
⚠️ 本项目的核心数据处理与分析由 PySpark 承担：
   clean_job.py / agg_job.py / analysis_job.py（见 run_pipeline.sh）
本脚本仅在**无 Spark 环境**时作为应急降级使用，不参与正式数据生产，
也不具备 Spark 版的深度分析能力（相关性/回归/聚类/离散度/异常检测）。

入口: bash run_pipeline.sh            # 正式主链路（PySpark）
      bash run_pipeline.sh --fallback # 应急降级（本脚本）

读取合并 JSONL -> 清洗 -> 写 house_listing + 6 张基础统计表。
依赖: pymysql（仅此一个第三方库）。
"""
import os
import re
import json
import pymysql
from collections import defaultdict

COMBINED = "/home/lenovo/housing-data/raw/_combined/raw.json"
ETL_BATCH = "2026-09-10"

MYSQL = dict(host="localhost", port=3306, user="housing", password="housing123",
             database="housing", charset="utf8mb4")


def _num(s):
    """提取数值: '33,423元/平' -> 33423.0, '212' -> 212.0, '' -> None"""
    if s is None:
        return None
    m = re.sub(r"[^0-9.]", "", str(s))
    if m in ("", ".", None):
        return None
    try:
        return float(m)
    except ValueError:
        return None


def clean(records):
    out = []
    seen = set()
    for r in records:
        district = (r.get("district") or "").strip()
        total = _num(r.get("total_price"))
        unit = _num(r.get("unit_price"))
        area = _num(r.get("area"))
        if not district or total is None or unit is None or area is None:
            continue
        # 非关键字段缺失填默认
        orientation = (r.get("orientation") or "未知").strip() or "未知"
        biz_circle = (r.get("biz_circle") or "").strip()
        if not biz_circle:
            biz_circle = district + "未知商圈"
        community = (r.get("community") or "未知小区").strip() or "未知小区"
        layout = (r.get("layout") or "未知户型").strip() or "未知户型"
        title = (r.get("title") or "").strip()
        image_url = (r.get("image_url") or "").strip()
        detail_url = (r.get("detail_url") or "").strip()
        # 楼层解析
        floor = r.get("floor") or ""
        if "高楼层" in floor:
            floor_level = "高"
        elif "中楼层" in floor:
            floor_level = "中"
        elif "低楼层" in floor:
            floor_level = "低"
        else:
            floor_level = "中"
        # 异常过滤
        if not (1000 <= unit <= 200000 and 10 <= area <= 1000):
            continue
        listing_date = (r.get("listing_date") or "").strip()
        # 去重主键
        key = (r.get("city"), community, layout, round(area, 2), round(total, 2),
               listing_date, detail_url)
        if key in seen:
            continue
        seen.add(key)
        out.append({
            "community": community[:128],
            "district": district[:64],
            "biz_circle": biz_circle[:64],
            "layout": layout[:32],
            "area": round(area, 2),
            "orientation": orientation[:32],
            "floor_level": floor_level[:32],
            "total_price": round(total, 2),
            "unit_price": round(unit, 2),
            "listing_date": listing_date or None,
            "city": r.get("city") or "未知",
            "source": (r.get("source") or "lianjia")[:32],
            "title": title[:255],
            "image_url": image_url[:512],
            "detail_url": detail_url[:512],
            "favorite_count": int(r.get("favorite_count") or 0),
            "view_count": int(r.get("view_count") or 0),
            "etl_batch": ETL_BATCH,
        })
    return out


def linreg_predict(values, future=3):
    n = len(values)
    if n < 2:
        return []
    xs = list(range(n))
    xbar = sum(xs) / n
    ybar = sum(values) / n
    den = sum((x - xbar) ** 2 for x in xs)
    if den == 0:
        return []
    num = sum((xs[i] - xbar) * (values[i] - ybar) for i in range(n))
    slope = num / den
    intercept = ybar - slope * xbar
    return [max(round(intercept + slope * (n - 1 + k), 2), 0) for k in range(1, future + 1)]


def agg(cleaned):
    # 1) region_avg
    reg = defaultdict(lambda: [0, 0.0, 0.0])  # city|district -> [cnt, sum_unit, sum_total]
    # 2) layout
    lay = defaultdict(lambda: [0, 0.0, 0])  # cnt, sum_unit_price, sum_favorite
    # 3) area_bucket
    ab = defaultdict(lambda: [0, 0.0])
    # 4) community
    com = defaultdict(lambda: [0, 0.0, 0])  # city|community|district: cnt, sum_unit, sum_fav
    com_img = {}  # (city, community) -> 代表房源图片(用于前端 hover)
    # 5) monthly
    mon = defaultdict(lambda: [0, 0.0])  # city|month

    def bucket(a):
        if a < 60: return "<60㎡"
        if a < 90: return "60-90㎡"
        if a < 120: return "90-120㎡"
        if a < 144: return "120-144㎡"
        if a < 200: return "144-200㎡"
        return ">200㎡"

    for r in cleaned:
        c = r["city"]; d = r["district"]
        reg[(c, d)][0] += 1; reg[(c, d)][1] += r["unit_price"]; reg[(c, d)][2] += r["total_price"]
        fav = int(r.get("favorite_count") or 0)
        lay[(c, r["layout"])][0] += 1; lay[(c, r["layout"])][1] += r["unit_price"]; lay[(c, r["layout"])][2] += fav
        b = bucket(r["area"])
        ab[(c, b)][0] += 1; ab[(c, b)][1] += r["unit_price"]
        com[(c, r["community"], d)][0] += 1; com[(c, r["community"], d)][1] += r["unit_price"]; com[(c, r["community"], d)][2] += fav
        month = (r["listing_date"] or "")[:7]
        if month:
            mon[(c, month)][0] += 1; mon[(c, month)][1] += r["unit_price"]
        # 记录该小区的代表图（用于前端 hover 展示）
        ck = (c, r["community"])
        if ck not in com_img:
            com_img[ck] = (r.get("image_url") or "")[:512]

    region_rows = []
    for (c, d), v in reg.items():
        region_rows.append((c, d, round(v[1] / v[0], 2), round(v[2] / v[0], 2), v[0]))
    region_rows.sort(key=lambda x: (x[0], -x[4]))

    layout_rows = []
    for (c, l), v in lay.items():
        layout_rows.append((c, l, v[0], round(v[1] / v[0], 2)))
    layout_rows.sort(key=lambda x: (x[0], -x[2]))

    # 5.5) 最受欢迎户型（按关注量 + 挂牌量双维度）
    popular_rows = []
    by_city_layout = defaultdict(list)
    for (c, l), v in lay.items():
        by_city_layout[c].append((c, l, v[0], v[2], round(v[1] / v[0], 2)))
    for c, lst in by_city_layout.items():
        # 优先按关注量排序；关注量相同时按挂牌量
        lst.sort(key=lambda x: (-x[3], -x[2]))
        top = lst[0]
        popular_rows.append((c, top[1], top[2], top[3], top[4], "popular"))

    area_rows = []
    order = ["<60㎡", "60-90㎡", "90-120㎡", "120-144㎡", "144-200㎡", ">200㎡"]
    for (c, b), v in ab.items():
        area_rows.append((c, b, v[0], round(v[1] / v[0], 2)))
    area_rows.sort(key=lambda x: (x[0], order.index(x[1]) if x[1] in order else 99))

    # community top10 per city
    com_by_city = defaultdict(list)
    for (c, comm, d), v in com.items():
        com_by_city[c].append((c, comm, d, v[0], round(v[1] / v[0], 2), com_img.get((c, comm), "")))
    community_rows = []
    for c, lst in com_by_city.items():
        lst.sort(key=lambda x: (-x[3], -x[4]))
        community_rows.extend(lst[:10])

    # monthly per city (all months)
    monthly_rows = []
    for (c, m), v in mon.items():
        monthly_rows.append((c, m, round(v[1] / v[0], 2), v[0]))
    monthly_rows.sort(key=lambda x: (x[0], x[1]))

    # predict per city
    pred_rows = []
    by_city_months = defaultdict(list)
    for (c, m), v in mon.items():
        by_city_months[c].append((m, round(v[1] / v[0], 2)))
    for c, lst in by_city_months.items():
        lst.sort(key=lambda x: x[0])
        months = [x[0] for x in lst]
        vals = [x[1] for x in lst]
        preds = linreg_predict(vals, 3)
        if not preds:
            continue
        y, mo = int(months[-1][:4]), int(months[-1][5:7])
        for yp in preds:
            mo += 1
            if mo > 12:
                mo = 1; y += 1
            pred_rows.append((c, f"{y:04d}-{mo:02d}", yp))

    return dict(region=region_rows, layout=layout_rows, area=area_rows,
                community=community_rows, monthly=monthly_rows, predict=pred_rows,
                popular_layout=popular_rows)


def main():
    # 读取合并原始数据
    recs = []
    with open(COMBINED, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    print(f"[ingest] 读取原始 {len(recs)} 条")

    cleaned = clean(recs)
    print(f"[ingest] 清洗后 {len(cleaned)} 条（去重+异常过滤）")

    conn = pymysql.connect(**MYSQL)
    try:
        with conn.cursor() as cur:
            # 保证 stat_community_top10 含 image_url 列（ddl-auto=none，需手动补列）
            try:
                cur.execute("ALTER TABLE stat_community_top10 ADD COLUMN image_url VARCHAR(512)")
                conn.commit()
            except pymysql.MySQLError as e:
                if e.args[0] != 1060:  # 1060=Duplicate column，可忽略
                    raise
            # 保证 house_listing 含 favorite_count / view_count 列
            for col_sql in [
                "ALTER TABLE house_listing ADD COLUMN favorite_count INT DEFAULT 0",
                "ALTER TABLE house_listing ADD COLUMN view_count INT DEFAULT 0"
            ]:
                try:
                    cur.execute(col_sql); conn.commit()
                except pymysql.MySQLError as e:
                    if e.args[0] != 1060:
                        raise
            # 保证 stat_popular_layout 表存在
            cur.execute("""
                CREATE TABLE IF NOT EXISTS stat_popular_layout (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    city VARCHAR(32),
                    layout VARCHAR(32),
                    listing_cnt BIGINT,
                    favorite_count BIGINT,
                    avg_unit_price DECIMAL(12,2),
                    rank_type VARCHAR(16)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            conn.commit()
            # 写 house_listing（先清空再插入，保证幂等）
            cur.execute("DELETE FROM house_listing")
            cols = ["community", "district", "biz_circle", "layout", "area", "orientation",
                    "floor_level", "total_price", "unit_price", "listing_date", "city", "source",
                    "title", "image_url", "detail_url", "favorite_count", "view_count", "etl_batch"]
            placeholders = ", ".join(["%s"] * len(cols))
            sql = f"INSERT INTO house_listing ({', '.join(cols)}) VALUES ({placeholders})"
            cur.executemany(sql, [[r.get(c, 0 if c in ("favorite_count", "view_count") else "") for c in cols] for r in cleaned])
            conn.commit()
            print(f"[ingest] house_listing 写入 {len(cleaned)} 行")

            stats = agg(cleaned)

            def write_tbl(table, cols, rows):
                cur.execute(f"DELETE FROM {table}")
                ph = ", ".join(["%s"] * len(cols))
                cur.executemany(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({ph})", rows)
                conn.commit()
                print(f"[ingest] {table}: {len(rows)} 行")

            write_tbl("stat_region_avg", ["city", "district", "avg_unit_price", "avg_total_price", "listing_cnt"], stats["region"])
            write_tbl("stat_layout_dist", ["city", "layout", "cnt", "avg_unit_price"], stats["layout"])
            write_tbl("stat_area_bucket", ["city", "area_bucket", "cnt", "avg_unit_price"], stats["area"])
            write_tbl("stat_community_top10", ["city", "community", "district", "listing_cnt", "avg_unit_price", "image_url"], stats["community"])
            write_tbl("stat_monthly_trend", ["city", "month", "avg_unit_price", "listing_cnt"], stats["monthly"])
            write_tbl("stat_predict", ["city", "month", "predicted_unit_price"], stats["predict"])
            write_tbl("stat_popular_layout", ["city", "layout", "listing_cnt", "favorite_count", "avg_unit_price", "rank_type"], stats["popular_layout"])
    finally:
        conn.close()

    print("[ingest] DONE")


if __name__ == "__main__":
    main()
