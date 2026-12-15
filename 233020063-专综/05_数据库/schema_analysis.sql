-- ===========================================================
-- PySpark 深度分析层表结构（ddl-auto: none，需手工维护）
-- 由 analysis_job.py 通过 Spark JDBC 写入
-- ===========================================================

-- 1) Pearson 相关性分析（全量 ALL + 按城市分组）
CREATE TABLE IF NOT EXISTS stat_correlation (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  city VARCHAR(32),
  feature VARCHAR(64),
  target VARCHAR(64),
  pearson_r DOUBLE,
  sample_cnt BIGINT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2) 区域单价离散度（标准差 / 变异系数 / 四分位数）
CREATE TABLE IF NOT EXISTS stat_region_dispersion (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  city VARCHAR(32),
  district VARCHAR(64),
  listing_cnt BIGINT,
  avg_unit_price DECIMAL(12,2),
  std_unit_price DECIMAL(12,2),
  cv DOUBLE,
  p25 DECIMAL(12,2),
  p50 DECIMAL(12,2),
  p75 DECIMAL(12,2),
  min_unit_price DECIMAL(12,2),
  max_unit_price DECIMAL(12,2)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3) Spark MLlib 回归模型评估
CREATE TABLE IF NOT EXISTS stat_model_eval (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  scope VARCHAR(32),
  model_name VARCHAR(64),
  algorithm VARCHAR(128),
  rmse DOUBLE,
  r2 DOUBLE,
  mae DOUBLE,
  train_cnt BIGINT,
  test_cnt BIGINT,
  feature_cnt INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4) 回归特征权重（标准化系数）
CREATE TABLE IF NOT EXISTS stat_feature_weight (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  scope VARCHAR(32),
  feature VARCHAR(64),
  coefficient DOUBLE,
  rank_no INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5) KMeans 价格分群
CREATE TABLE IF NOT EXISTS stat_price_cluster (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  city VARCHAR(32),
  cluster_id INT,
  cluster_label VARCHAR(64),
  cnt BIGINT,
  avg_unit_price DOUBLE,
  avg_area DOUBLE,
  avg_total_price DOUBLE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6) IQR 异常检测
CREATE TABLE IF NOT EXISTS stat_outlier (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  city VARCHAR(32),
  total_cnt BIGINT,
  outlier_cnt BIGINT,
  outlier_ratio DOUBLE,
  lower_bound DOUBLE,
  upper_bound DOUBLE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 7) 已有 stat_predict 增加模型来源列（兼容原有 3 列，后端实体不受影响）
-- 注意：MySQL 8.4 不支持 ADD COLUMN IF NOT EXISTS，由 run_pipeline.sh 中的
-- ensure_columns.sh 通过 information_schema 判断后按需执行，保证脚本幂等。
