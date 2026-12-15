#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PySpark 数据清洗作业（核心处理层 · 第 1 阶段）
==================================================================
全部清洗逻辑由 Spark SQL / DataFrame API 完成，不使用 Pandas 或行级 Python 循环。
读原始 JSONL(本地文件/HDFS 二选一) -> 数值化 -> 缺失处理 -> 字段解析
-> 异常过滤 -> 组合主键去重 -> 数据质量统计 -> 写 MySQL house_listing

运行: spark-submit clean_job.py [batch_tag]
"""
import sys
import os
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType

URL = "jdbc:mysql://127.0.0.1:3306/housing?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai"
USER = "housing"
PWD = "housing123"
DRV = "com.mysql.cj.jdbc.Driver"
TABLE = "house_listing"

COMBINED = "/home/lenovo/housing-data/raw/_combined/raw.json"
BATCH = sys.argv[1] if len(sys.argv) > 1 else "spark-etl"


def main():
    spark = (SparkSession.builder.appName("housing-clean")
             .master("local[*]").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")

    if os.path.exists(COMBINED):
        raw_path = "file://" + COMBINED
    else:
        city = sys.argv[1] if len(sys.argv) > 1 else "成都"
        batch = sys.argv[2] if len(sys.argv) > 2 else "auto"
        local = "/home/lenovo/housing-data/raw/%s/%s/raw.json" % (city, batch)
        raw_path = ("file://" + local if os.path.exists(local)
                    else "hdfs:///housing/raw/%s/%s/raw.json" % (city, batch))

    print("[clean] 读取原始数据: %s" % raw_path)
    df = spark.read.json(raw_path)
    raw_cnt = df.count()
    print("[clean] 原始记录数: %d" % raw_cnt)

    # 兼容不同批次爬虫字段：缺失的可选列统一补空，避免后续 F.col() 报列不存在
    for c in ["favorite_count", "view_count", "floor", "orientation",
              "biz_circle", "community", "layout", "title", "image_url",
              "detail_url", "source", "build_year", "crawl_date", "batch",
              "source_platform", "date_source", "area_source"]:
        if c not in df.columns:
            df = df.withColumn(c, F.lit(""))

    # ---- 1) 字段数值化：Spark SQL 正则去千分位与单位 ----
    def _num(col):
        return F.regexp_replace(F.col(col).cast("string"), r"[^0-9.]", "").cast(DoubleType())

    df = (df.withColumn("area_num", _num("area"))
            .withColumn("total_num", _num("total_price"))
            .withColumn("unit_num", _num("unit_price")))

    # ---- 2) 缺失值：关键字段丢弃，非关键字段填充 ----
    after_null = (df.filter(
        F.col("district").isNotNull() & (F.length(F.trim(F.col("district"))) > 0)
        & F.col("total_num").isNotNull() & F.col("unit_num").isNotNull()
        & F.col("area_num").isNotNull()))
    null_drop = raw_cnt - after_null.count()
    df = (after_null
          .fillna({"orientation": "未知", "biz_circle": "", "community": "未知小区",
                   "layout": "未知户型", "title": "", "image_url": "",
                   "detail_url": "", "source": "lianjia"})
          .fillna({"favorite_count": 0, "view_count": 0}))

    # ---- 3) 字段解析：楼层编码 / 商圈回退 / 关注度数值化 ----
    df = (df
          .withColumn("floor_level",
                      F.when(F.col("floor").contains("高楼层") | F.col("floor").contains("高层"), "高")
                       .when(F.col("floor").contains("中楼层") | F.col("floor").contains("中层"), "中")
                       .when(F.col("floor").contains("低楼层") | F.col("floor").contains("低层")
                             | F.col("floor").contains("底层"), "低")
                       .otherwise("中"))
          .withColumn("biz_circle",
                      F.when(F.length(F.trim(F.col("biz_circle"))) == 0,
                             F.concat(F.col("district"), F.lit("未知商圈")))
                       .otherwise(F.col("biz_circle")))
          .withColumn("favorite_num",
                      F.coalesce(F.regexp_replace(F.col("favorite_count").cast("string"),
                                                  r"[^0-9]", "").cast(IntegerType()),
                                 F.lit(0)))
          .withColumn("view_num",
                      F.coalesce(F.regexp_replace(F.col("view_count").cast("string"),
                                                  r"[^0-9]", "").cast(IntegerType()),
                                 F.lit(0))))

    # ---- 3.5) 区域名规范化：同一行政区只保留一个标签 ----
    # 站点偶发把商圈名与行政区名连写（青白江青白江区、崂山崂山区），
    # 链家与房天下还存在带「区」/不带「区」两种写法；若不统一，
    # 下游 groupBy(city, district) 会把同一范围拆成多个分组，图上出现重复标签。
    district_alias = {
        "青白江": "青白江区",
        "青白江青白江区": "青白江区",
        "崂山崂山区": "崂山区",
        "巴南巴南区": "巴南区",
        "渝北渝北区": "渝北区",
    }
    alias_map = F.create_map(*[x for k, v in district_alias.items()
                               for x in (F.lit(k), F.lit(v))])
    df = (df.withColumn("district",
                        F.regexp_replace(F.trim(F.col("district")),
                                        r"^(.{2,4}?)\1区$", "$1区"))
            .withColumn("district",
                        F.coalesce(alias_map[F.col("district")], F.col("district"))))

    # ---- 4) 异常值过滤：单价 1000~200000，面积 10~1000 ----
    abnormal = df.filter(
        ~((F.col("unit_num") >= 1000) & (F.col("unit_num") <= 200000)
          & (F.col("area_num") >= 10) & (F.col("area_num") <= 1000))).count()
    df = df.filter((F.col("unit_num") >= 1000) & (F.col("unit_num") <= 200000)
                   & (F.col("area_num") >= 10) & (F.col("area_num") <= 1000))

    # ---- 5) 组合主键去重（Spark dropDuplicates，含 detail_url 唯一标识）----
    before_dedup = df.count()
    keys = ["city", "community", "layout", "area_num", "total_num",
            "listing_date", "detail_url"]
    df = df.dropDuplicates(keys)
    dup_drop = before_dedup - df.count()

    # ---- 6) 目标列投影 ----
    clean = df.select(
        F.col("community"), F.col("district"), F.col("biz_circle"), F.col("layout"),
        F.round(F.col("area_num"), 2).alias("area"), F.col("orientation"),
        F.col("floor_level"),
        F.round(F.col("total_num"), 2).alias("total_price"),
        F.round(F.col("unit_num"), 2).alias("unit_price"),
        F.to_date(F.col("listing_date")).alias("listing_date"),
        F.col("city"), F.col("source"),
        F.col("title"), F.col("image_url"), F.col("detail_url"),
        F.col("favorite_num").alias("favorite_count"),
        F.col("view_num").alias("view_count"),
        F.lit(BATCH).alias("etl_batch"),
        F.col("build_year"), F.col("crawl_date"), F.col("batch"),
        F.col("source_platform"), F.col("date_source"),
        F.col("area_source"))

    clean_cnt = clean.count()
    print("[clean] 数据质量报告: 原始=%d, 缺失丢弃=%d, 异常丢弃=%d, 重复丢弃=%d, 入库=%d"
          % (raw_cnt, null_drop, abnormal, dup_drop, clean_cnt))
    print("[clean] 城市数=%d" % clean.select("city").distinct().count())

    # ---- 7) Spark JDBC 写 MySQL（truncate 保证幂等，不重建表）----
    (clean.write.format("jdbc").mode("overwrite")
          .option("url", URL).option("dbtable", TABLE)
          .option("user", USER).option("password", PWD).option("driver", DRV)
          .option("truncate", "true").option("batchsize", "2000").save())
    print("[clean] 已写入 MySQL.%s (%d 行)" % (TABLE, clean_cnt))

    spark.stop()


if __name__ == "__main__":
    main()
