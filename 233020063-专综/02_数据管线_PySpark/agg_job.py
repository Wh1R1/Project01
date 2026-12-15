#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PySpark 分组聚合作业（核心处理层 · 第 2 阶段）
==================================================================
全部统计口径由 Spark SQL / DataFrame API 计算，不使用 Pandas 或 Python 循环聚合。
读 MySQL house_listing -> groupBy/agg + Window 窗口函数 -> 写 6 张 stat_* 基础表。

注意：价格预测已移交 analysis_job.py，由 Spark MLlib 线性回归完成（本作业不再
包含任何纯 Python 建模逻辑）。

运行: spark-submit agg_job.py
"""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

URL = "jdbc:mysql://127.0.0.1:3306/housing?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai"
USER = "housing"
PWD = "housing123"
DRV = "com.mysql.cj.jdbc.Driver"


def write(df, table):
    (df.write.format("jdbc").mode("overwrite")
       .option("url", URL).option("dbtable", table)
       .option("user", USER).option("password", PWD).option("driver", DRV)
       .option("truncate", "true").option("batchsize", "2000").save())
    print("[agg] 写入 %-26s %5d 行" % (table, df.count()))


def main():
    spark = (SparkSession.builder.appName("housing-agg")
             .master("local[*]").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")

    src = (spark.read.format("jdbc").option("url", URL)
           .option("dbtable", "house_listing")
           .option("user", USER).option("password", PWD)
           .option("driver", DRV).load()).cache()
    print("[agg] 房源数=%d, 城市数=%d"
          % (src.count(), src.select("city").distinct().count()))

    # ---- 1) 区域均价（按城市 + 行政区聚合）----
    region = (src.groupBy("city", "district")
              .agg(F.round(F.avg("unit_price"), 2).alias("avg_unit_price"),
                   F.round(F.avg("total_price"), 2).alias("avg_total_price"),
                   F.count("*").alias("listing_cnt"))
              .select("city", "district", "avg_unit_price",
                      "avg_total_price", "listing_cnt")
              .orderBy("city", F.col("listing_cnt").desc()))
    write(region, "stat_region_avg")

    # ---- 2) 户型分布 ----
    layout = (src.groupBy("city", "layout")
              .agg(F.count("*").alias("cnt"),
                   F.round(F.avg("unit_price"), 2).alias("avg_unit_price"))
              .select("city", "layout", "cnt", "avg_unit_price")
              .orderBy("city", F.col("cnt").desc()))
    write(layout, "stat_layout_dist")

    # ---- 3) 面积分段分布（Spark SQL when 分段）----
    area_bucket = (src.withColumn("area_bucket",
                    F.when(F.col("area") < 60, "<60㎡")
                     .when((F.col("area") >= 60) & (F.col("area") < 90), "60-90㎡")
                     .when((F.col("area") >= 90) & (F.col("area") < 120), "90-120㎡")
                     .when((F.col("area") >= 120) & (F.col("area") < 144), "120-144㎡")
                     .when((F.col("area") >= 144) & (F.col("area") < 200), "144-200㎡")
                     .otherwise(">200㎡"))
                  .groupBy("city", "area_bucket")
                  .agg(F.count("*").alias("cnt"),
                       F.round(F.avg("unit_price"), 2).alias("avg_unit_price"))
                  .select("city", "area_bucket", "cnt", "avg_unit_price"))
    write(area_bucket, "stat_area_bucket")

    # ---- 4) 小区 Top10（Window.partitionBy + row_number，含代表图）----
    w = Window.partitionBy("city").orderBy(F.col("listing_cnt").desc(),
                                           F.col("avg_unit_price").desc())
    community = (src.groupBy("city", "community", "district")
                 .agg(F.count("*").alias("listing_cnt"),
                      F.round(F.avg("unit_price"), 2).alias("avg_unit_price"),
                      # 房天下列表页的懒加载占位图（loading*.gif）不是房源实拍，
                      # 先置空再交给 first(ignorenulls=True)，保证每个小区取到的是真实图片
                      F.first(
                          F.when((F.col("image_url").isNotNull())
                                 & (F.col("image_url") != "")
                                 & (~F.lower(F.col("image_url")).like("%loading%")),
                                 F.col("image_url")),
                          ignorenulls=True).alias("image_url"))
                 .withColumn("rn", F.row_number().over(w))
                 .filter(F.col("rn") <= 10)
                 .select("city", "community", "district", "listing_cnt",
                         "avg_unit_price", "image_url"))
    write(community, "stat_community_top10")

    # ---- 5) 月度走势 ----
    monthly = (src.filter(F.col("listing_date").isNotNull())
               .withColumn("month", F.date_format("listing_date", "yyyy-MM"))
               .groupBy("city", "month")
               .agg(F.round(F.avg("unit_price"), 2).alias("avg_unit_price"),
                    F.count("*").alias("listing_cnt"))
               .select("city", "month", "avg_unit_price", "listing_cnt")
               .orderBy("city", "month"))
    write(monthly, "stat_monthly_trend")

    # ---- 6) 最受欢迎户型（关注度 + 挂牌量双维度，Window 排名）----
    pop_base = (src.groupBy("city", "layout")
                .agg(F.count("*").alias("listing_cnt"),
                     F.sum(F.coalesce(F.col("favorite_count"), F.lit(0))).alias("favorite_count"),
                     F.round(F.avg("unit_price"), 2).alias("avg_unit_price")))
    pw = Window.partitionBy("city").orderBy(F.col("favorite_count").desc(),
                                            F.col("listing_cnt").desc())
    popular = (pop_base.withColumn("rn", F.row_number().over(pw))
               .filter(F.col("rn") == 1)
               .select("city", "layout", "listing_cnt", "favorite_count",
                       "avg_unit_price", F.lit("popular").alias("rank_type")))
    write(popular, "stat_popular_layout")

    print("[agg] DONE —— 6 张基础聚合表全部由 Spark SQL 产出")
    spark.stop()


if __name__ == "__main__":
    main()
