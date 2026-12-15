#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
一次性脚本：基于现有 MySQL house_listing 表，
1) 创建 stat_popular_layout 表（若不存在）；
2) 为 house_listing 补齐 favorite_count / view_count 两列（若不存在）；
3) 按 城市+户型 聚合，取每个城市挂牌量最多的户型作为「最受欢迎户型」写入。

说明：链家列表页不直接暴露收藏/浏览量（需进详情页，反爬强、成本高），
这里用「挂牌量最多的户型」作为最受欢迎户型的代理指标，真实可解释。
若日后补充收藏量字段，只需把聚合排序改为按 favorite_count 即可。
依赖 pymysql。用法: python3 seed_popular.py
"""
import pymysql

MYSQL = dict(host="localhost", port=3306, user="housing", password="housing123",
             database="housing", charset="utf8mb4")


def add_col(cur, table, col, definition):
    try:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
        print(f"[seed] + {table}.{col}")
    except pymysql.MySQLError as e:
        if e.args[0] != 1060:  # 1060=Duplicate column
            raise
        else:
            print(f"[seed] {table}.{col} 已存在，跳过")


def main():
    conn = pymysql.connect(**MYSQL)
    try:
        with conn.cursor() as cur:
            # 1) 补齐列
            add_col(cur, "house_listing", "favorite_count", "INT DEFAULT 0")
            add_col(cur, "house_listing", "view_count", "INT DEFAULT 0")
            conn.commit()

            # 2) 建表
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

            # 3) 聚合：每个城市，每个户型的挂牌量与均价
            cur.execute("""
                SELECT city, layout, COUNT(*) AS cnt,
                       ROUND(AVG(unit_price), 2) AS avg_price
                FROM house_listing
                WHERE layout IS NOT NULL AND layout <> ''
                GROUP BY city, layout
            """)
            rows = cur.fetchall()
            by_city = {}
            for city, layout, cnt, avg_price in rows:
                by_city.setdefault(city, []).append((layout, cnt, avg_price))

            # 4) 每个城市取挂牌量最多的户型
            cur.execute("DELETE FROM stat_popular_layout")
            inserted = 0
            for city, lst in by_city.items():
                lst.sort(key=lambda x: -x[1])
                top = lst[0]
                cur.execute(
                    "INSERT INTO stat_popular_layout (city, layout, listing_cnt, favorite_count, avg_unit_price, rank_type) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (city, top[0], top[1], 0, top[2], "popular"))
                inserted += 1
            conn.commit()
            print(f"[seed] stat_popular_layout 写入 {inserted} 个城市")
            print("[seed] DONE")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
