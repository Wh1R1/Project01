#!/usr/bin/env bash
# ==================================================================
# 二手房数据看板 —— PySpark 主数据管线（默认入口）
#
#   [1/5] 合并多城市原始 JSONL（轻量 I/O，非计算）
#   [2/5] 建表 / 补列（幂等）
#   [3/5] PySpark 清洗       clean_job.py      -> house_listing
#   [4/5] PySpark 分组聚合   agg_job.py        -> 6 张 stat_* 基础表
#   [5/5] PySpark 深度分析   analysis_job.py   -> 7 张分析表 + MLlib 模型
#
# 全部数据处理与分析由 Spark 承担；ingest.py 仅作为无 Spark 环境时的降级备用。
# 用法: bash run_pipeline.sh            # 完整跑
#       bash run_pipeline.sh --fallback # 降级用纯 Python（仅应急）
# ==================================================================
set -e

export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export SPARK_HOME=/opt/spark
# 纯净 PATH：避免 Windows 侧 shim 注入带空格/括号的路径
export PATH=$JAVA_HOME/bin:/opt/miniconda3/envs/py311/bin:/usr/bin:/bin

PY=/opt/miniconda3/envs/py311/bin/python
SPARK=/opt/spark/bin/spark-submit
PIPE=/home/lenovo/housing-pipeline
MYSQL=/usr/bin/mysql
DB_ARGS="-h127.0.0.1 -uhousing -phousing123 housing"

if [ "${1:-}" = "--fallback" ]; then
  echo "===== [降级] 纯 Python ingest.py（非 Spark，仅应急）====="
  $PY $PIPE/ingest.py
  exit 0
fi

echo "===== [1/5] 合并多城市原始 JSONL ====="
$PY $PIPE/combine_raw.py

echo "===== [2/5] 建表 / 补列（幂等）====="
$MYSQL $DB_ARGS < $PIPE/schema_analysis.sql 2>/dev/null
HAS=$($MYSQL $DB_ARGS -N -B -e "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='housing' AND TABLE_NAME='stat_predict' AND COLUMN_NAME='model_name';" 2>/dev/null)
if [ "$HAS" = "0" ]; then
  $MYSQL $DB_ARGS -e "ALTER TABLE stat_predict ADD COLUMN model_name VARCHAR(128);" 2>/dev/null
fi
echo "[schema] OK"

echo "===== [3/5] PySpark 清洗入库 house_listing ====="
$SPARK --master "local[*]" $PIPE/clean_job.py 2>&1 | tee /tmp/clean_run.log | grep -E "^\[clean\]" || true

echo "===== [4/5] PySpark 分组聚合 stat_* ====="
$SPARK --master "local[*]" $PIPE/agg_job.py 2>&1 | tee /tmp/agg_run.log | grep -E "^\[agg\]" || true

echo "===== [5/5] PySpark 深度分析（相关/离散/回归/聚类/预测/异常）====="
$SPARK --master "local[*]" $PIPE/analysis_job.py 2>&1 | tee /tmp/analysis_run.log | grep -E "^\[analysis\]" || true

echo "===== 校验入库行数 ====="
$MYSQL $DB_ARGS -e "
SELECT 'house_listing' t, COUNT(*) c FROM house_listing
UNION ALL SELECT 'stat_region_avg', COUNT(*) FROM stat_region_avg
UNION ALL SELECT 'stat_popular_layout', COUNT(*) FROM stat_popular_layout
UNION ALL SELECT 'stat_correlation', COUNT(*) FROM stat_correlation
UNION ALL SELECT 'stat_region_dispersion', COUNT(*) FROM stat_region_dispersion
UNION ALL SELECT 'stat_model_eval', COUNT(*) FROM stat_model_eval
UNION ALL SELECT 'stat_feature_weight', COUNT(*) FROM stat_feature_weight
UNION ALL SELECT 'stat_price_cluster', COUNT(*) FROM stat_price_cluster
UNION ALL SELECT 'stat_predict', COUNT(*) FROM stat_predict
UNION ALL SELECT 'stat_outlier', COUNT(*) FROM stat_outlier;" 2>/dev/null
echo "===== DONE (PySpark 主链路) ====="
