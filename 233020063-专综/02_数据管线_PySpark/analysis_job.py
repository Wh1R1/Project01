#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PySpark 深度分析作业（本项目的核心计算层）
==================================================================
本作业完全由 Spark SQL / DataFrame API / Spark MLlib 承担数据处理与分析，
不再依赖 Pandas 或纯 Python 循环。输入为 MySQL house_listing（由 clean_job.py
清洗产出），输出 6 张统计分析表供后端 API 与前端看板消费。

分析内容：
  1) 特征工程       —— Spark SQL 正则解析户型(室/厅)、楼层编码、面积段，构造特征矩阵
  2) 相关性分析     —— pyspark.ml.stat.Correlation 计算 Pearson 相关矩阵（全量）
                        + 按城市分组的 F.corr 相关系数
  3) 离散度统计     —— stddev / 变异系数 CV / percentile_approx 分位数（按城市+行政区）
  4) 价格回归建模   —— VectorAssembler + StringIndexer + Spark MLlib LinearRegression
                        多特征回归预测单价，RegressionEvaluator 输出 RMSE/R2/MAE
  5) 特征权重       —— 回归系数标准化后输出各特征影响程度
  6) 价格分群       —— StandardScaler + Spark MLlib KMeans 聚类，输出聚类中心
  7) 时序预测       —— Spark MLlib LinearRegression 拟合月度均价，预测未来 3 个月
  8) 异常检测       —— IQR 上下界识别价格异常房源

运行: spark-submit analysis_job.py
"""
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql.types import (StructType, StructField, StringType,
                               DoubleType, LongType, IntegerType)
from pyspark.ml.feature import VectorAssembler, StringIndexer, StandardScaler
from pyspark.ml.regression import LinearRegression
from pyspark.ml.evaluation import RegressionEvaluator
from pyspark.ml.clustering import KMeans
from pyspark.ml.stat import Correlation

URL = "jdbc:mysql://127.0.0.1:3306/housing?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai"
USER = "housing"
PWD = "housing123"
DRV = "com.mysql.cj.jdbc.Driver"

JDBC = dict(url=URL, user=USER, password=PWD, driver=DRV)


def write(df, table):
    (df.write.format("jdbc").mode("overwrite")
       .option("url", URL).option("dbtable", table)
       .option("user", USER).option("password", PWD).option("driver", DRV)
       .option("truncate", "true").option("batchsize", "2000").save())
    print("[analysis] 写入 %-26s %5d 行" % (table, df.count()))


def build_features(src):
    """Spark SQL 特征工程：全部用 DataFrame 变换，无 Python 行级循环。"""
    df = (src
          .withColumn("room_cnt",
                      F.regexp_extract(F.col("layout"), r"(\d+)室", 1).cast(IntegerType()))
          .withColumn("hall_cnt",
                      F.regexp_extract(F.col("layout"), r"(\d+)厅", 1).cast(IntegerType()))
          .withColumn("floor_code",
                      F.when(F.col("floor_level") == "低", 1.0)
                       .when(F.col("floor_level") == "中", 2.0)
                       .when(F.col("floor_level") == "高", 3.0)
                       .otherwise(2.0))
          .withColumn("area", F.col("area").cast(DoubleType()))
          .withColumn("total_price", F.col("total_price").cast(DoubleType()))
          .withColumn("unit_price", F.col("unit_price").cast(DoubleType()))
          .fillna({"room_cnt": 0, "hall_cnt": 0}))
    df = df.filter((F.col("unit_price") > 0) & (F.col("area") > 0))
    return df.cache()


def main():
    spark = (SparkSession.builder.appName("housing-deep-analysis")
             .master("local[*]").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    print("[analysis] Spark %s 启动，开始读取 house_listing" % spark.version)

    src = (spark.read.format("jdbc").option("url", URL)
           .option("dbtable", "house_listing")
           .option("user", USER).option("password", PWD)
           .option("driver", DRV).load())
    total = src.count()
    cities = src.select("city").distinct().count()
    print("[analysis] 房源 %d 条，覆盖 %d 个城市" % (total, cities))

    df = build_features(src)

    # ============ 1) 相关性分析：Pearson 相关矩阵（全量，Spark MLlib）============
    num_features = ["area", "room_cnt", "hall_cnt", "floor_code", "total_price", "unit_price"]
    va = VectorAssembler(inputCols=num_features, outputCol="corr_vec",
                         handleInvalid="skip")
    vec_df = va.transform(df).select("corr_vec")
    mat = Correlation.corr(vec_df, "corr_vec", "pearson").collect()[0][0].toArray()
    corr_rows = []
    label_idx = num_features.index("unit_price")
    for i, feat in enumerate(num_features):
        if feat == "unit_price":
            continue
        corr_rows.append(("ALL", feat, "unit_price", round(float(mat[i][label_idx]), 4), total))
    # 按城市分组的 Spark SQL corr（样本 >= 10 的城市才有统计意义）
    for feat in ["area", "room_cnt", "hall_cnt", "total_price"]:
        c = (df.groupBy("city")
               .agg(F.count("*").alias("n"),
                    F.corr(F.col(feat), F.col("unit_price")).alias("r"))
               .filter((F.col("n") >= 10) & F.col("r").isNotNull()))
        for row in c.collect():
            corr_rows.append((row["city"], feat, "unit_price",
                              round(float(row["r"]), 4), int(row["n"])))
    corr_schema = StructType([
        StructField("city", StringType()), StructField("feature", StringType()),
        StructField("target", StringType()), StructField("pearson_r", DoubleType()),
        StructField("sample_cnt", LongType())])
    write(spark.createDataFrame(corr_rows, corr_schema), "stat_correlation")

    # ============ 2) 离散度统计：stddev / CV / 分位数（按城市+行政区）============
    disp = (df.filter(F.col("district").isNotNull())
              .groupBy("city", "district")
              .agg(F.count("*").alias("listing_cnt"),
                   F.round(F.avg("unit_price"), 2).alias("avg_unit_price"),
                   F.round(F.stddev("unit_price"), 2).alias("std_unit_price"),
                   F.round(F.min("unit_price"), 2).alias("min_unit_price"),
                   F.round(F.max("unit_price"), 2).alias("max_unit_price"),
                   F.expr("percentile_approx(unit_price, array(0.25, 0.5, 0.75))").alias("pct"))
              .withColumn("cv", F.round(F.col("std_unit_price") / F.col("avg_unit_price"), 4))
              .withColumn("p25", F.round(F.col("pct").getItem(0), 2))
              .withColumn("p50", F.round(F.col("pct").getItem(1), 2))
              .withColumn("p75", F.round(F.col("pct").getItem(2), 2))
              .drop("pct")
              .filter(F.col("listing_cnt") >= 3)
              .orderBy("city", F.col("listing_cnt").desc()))
    disp = disp.select("city", "district", "listing_cnt", "avg_unit_price",
                       "std_unit_price", "cv", "p25", "p50", "p75",
                       "min_unit_price", "max_unit_price")
    write(disp, "stat_region_dispersion")

    # ============ 3) 多特征线性回归（Spark MLlib）============
    model_df = df.filter(F.col("district").isNotNull() & F.col("orientation").isNotNull())
    district_idx = StringIndexer(inputCol="district", outputCol="district_idx",
                                 handleInvalid="keep").fit(model_df)
    indexed = district_idx.transform(model_df)
    feat_cols = ["area", "room_cnt", "hall_cnt", "floor_code", "total_price", "district_idx"]
    assembler = VectorAssembler(inputCols=feat_cols, outputCol="raw_features",
                                handleInvalid="skip")
    feat_df = assembler.transform(indexed).select("unit_price", "raw_features", "city")
    scaler = StandardScaler(inputCol="raw_features", outputCol="features",
                            withStd=True, withMean=False).fit(feat_df)
    scaled = scaler.transform(feat_df).select("features", "unit_price")
    train, test = scaled.randomSplit([0.8, 0.2], seed=42)
    train, test = train.cache(), test.cache()
    lr = LinearRegression(featuresCol="features", labelCol="unit_price",
                          maxIter=100, regParam=0.3, elasticNetParam=0.0)
    lr_model = lr.fit(train)
    pred = lr_model.transform(test)
    rmse = RegressionEvaluator(labelCol="unit_price", predictionCol="prediction",
                               metricName="rmse").evaluate(pred)
    r2 = RegressionEvaluator(labelCol="unit_price", predictionCol="prediction",
                             metricName="r2").evaluate(pred)
    mae = RegressionEvaluator(labelCol="unit_price", predictionCol="prediction",
                              metricName="mae").evaluate(pred)
    print("[analysis] LinearRegression RMSE=%.2f R2=%.4f MAE=%.2f train=%d test=%d"
          % (rmse, r2, mae, train.count(), test.count()))

    eval_schema = StructType([
        StructField("scope", StringType()), StructField("model_name", StringType()),
        StructField("algorithm", StringType()), StructField("rmse", DoubleType()),
        StructField("r2", DoubleType()), StructField("mae", DoubleType()),
        StructField("train_cnt", LongType()), StructField("test_cnt", LongType()),
        StructField("feature_cnt", IntegerType())])
    write(spark.createDataFrame([(
        "ALL", "unit_price_prediction", "Spark MLlib LinearRegression",
        round(rmse, 2), round(r2, 4), round(mae, 2),
        train.count(), test.count(), len(feat_cols))], eval_schema), "stat_model_eval")

    # ============ 4) 特征权重（标准化回归系数）============
    coefs = lr_model.coefficients.toArray()
    weight_rows = [(f, round(float(coefs[i]), 2)) for i, f in enumerate(feat_cols)]
    weight_rows.sort(key=lambda x: abs(x[1]), reverse=True)
    w_schema = StructType([
        StructField("scope", StringType()), StructField("feature", StringType()),
        StructField("coefficient", DoubleType()), StructField("rank_no", IntegerType())])
    write(spark.createDataFrame(
        [("ALL", f, c, i + 1) for i, (f, c) in enumerate(weight_rows)], w_schema),
        "stat_feature_weight")

    # ============ 5) KMeans 价格分群（Spark MLlib）============
    cluster_va = VectorAssembler(inputCols=["area", "unit_price", "total_price"],
                                 outputCol="cluster_raw", handleInvalid="skip")
    cluster_scaler = StandardScaler(inputCol="cluster_raw", outputCol="cluster_features",
                                    withStd=True, withMean=False).fit(cluster_va.transform(df))
    cdf = cluster_scaler.transform(cluster_va.transform(df))
    km = KMeans(featuresCol="cluster_features", k=3, seed=42, maxIter=50)
    km_model = km.fit(cdf)
    clustered = km_model.transform(cdf)
    cl = (clustered.groupBy("prediction")
          .agg(F.count("*").alias("cnt"),
               F.round(F.avg("unit_price"), 2).alias("avg_unit_price"),
               F.round(F.avg("area"), 2).alias("avg_area"),
               F.round(F.avg("total_price"), 2).alias("avg_total_price"))
          .orderBy("avg_unit_price"))
    cl_rows = []
    labels = ["低单价 / 刚需型", "中单价 / 改善型", "高单价 / 高端型"]
    for i, row in enumerate(cl.collect()):
        name = labels[i] if i < len(labels) else "分群%d" % (i + 1)
        cl_rows.append(("ALL", int(row["prediction"]), name, int(row["cnt"]),
                        float(row["avg_unit_price"]), float(row["avg_area"]),
                        float(row["avg_total_price"])))
    cl_schema = StructType([
        StructField("city", StringType()), StructField("cluster_id", IntegerType()),
        StructField("cluster_label", StringType()), StructField("cnt", LongType()),
        StructField("avg_unit_price", DoubleType()), StructField("avg_area", DoubleType()),
        StructField("avg_total_price", DoubleType())])
    write(spark.createDataFrame(cl_rows, cl_schema), "stat_price_cluster")
    print("[analysis] KMeans 3 个分群完成，WSSSE=%.2f" % km_model.summary.trainingCost)

    # ============ 6) 时序预测：Spark MLlib 回归拟合月度均价 ============
    monthly = (df.filter(F.col("listing_date").isNotNull())
                 .withColumn("month", F.date_format("listing_date", "yyyy-MM"))
                 .groupBy("city", "month")
                 .agg(F.round(F.avg("unit_price"), 2).alias("avg_price"),
                      F.count("*").alias("cnt"))
                 .filter(F.col("cnt") >= 2))
    pred_schema = StructType([
        StructField("city", StringType()), StructField("month", StringType()),
        StructField("predicted_unit_price", DoubleType()),
        StructField("model_name", StringType())])
    pred_rows = []
    for c_row in monthly.select("city").distinct().collect():
        c = c_row["city"]
        mrows = (monthly.filter(F.col("city") == c)
                 .select("month", "avg_price").orderBy("month").collect())
        if len(mrows) < 3:
            continue
        # 用 Spark DataFrame + MLlib 线性回归拟合 (月份序号 -> 均价)
        seq = [(float(i), float(r["avg_price"])) for i, r in enumerate(mrows)]
        ts_df = spark.createDataFrame(seq, ["idx", "label"])
        ts_va = VectorAssembler(inputCols=["idx"], outputCol="features")
        ts_lr = LinearRegression(featuresCol="features", labelCol="label", maxIter=50)
        ts_model = ts_lr.fit(ts_va.transform(ts_df))
        last_y, last_m = int(mrows[-1]["month"][:4]), int(mrows[-1]["month"][5:7])
        future = spark.createDataFrame(
            [(float(len(mrows) - 1 + k),) for k in range(1, 4)], ["idx"])
        for k, pr in enumerate(ts_model.transform(ts_va.transform(future))
                               .select("prediction").collect(), start=1):
            mm = last_m + k
            yy = last_y
            while mm > 12:
                mm -= 12
                yy += 1
            pred_rows.append((c, "%04d-%02d" % (yy, mm),
                              round(max(float(pr["prediction"]), 0.0), 2),
                              "Spark MLlib LinearRegression"))
    if pred_rows:
        write(spark.createDataFrame(pred_rows, pred_schema), "stat_predict")
    else:
        print("[analysis] 月度样本不足，跳过时序预测")

    # ============ 7) 异常检测：IQR 上下界 ============
    q = (df.agg(F.expr("percentile_approx(unit_price, array(0.25, 0.75))").alias("q"))
           .collect()[0]["q"])
    q1, q3 = float(q[0]), float(q[1])
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    out = (df.groupBy("city")
             .agg(F.count("*").alias("total_cnt"),
                  F.sum(F.when((F.col("unit_price") < low) | (F.col("unit_price") > high), 1)
                        .otherwise(0)).alias("outlier_cnt")))
    out = (out.withColumn("outlier_ratio",
                          F.round(F.col("outlier_cnt") / F.col("total_cnt"), 4))
              .withColumn("lower_bound", F.lit(round(low, 2)))
              .withColumn("upper_bound", F.lit(round(high, 2)))
              .select("city", "total_cnt", "outlier_cnt", "outlier_ratio",
                      "lower_bound", "upper_bound"))
    write(out, "stat_outlier")

    print("[analysis] DONE —— 全部分析由 PySpark 完成")
    spark.stop()


if __name__ == "__main__":
    main()
