package com.housing.backend.service;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * PySpark 深度分析结果查询服务。
 * 这些统计表由 analysis_job.py（Spark SQL / Spark MLlib）离线计算产出，
 * 本层只做只读查询，不承载任何计算逻辑（离线计算与在线服务解耦）。
 */
@Service
public class AnalysisService {

    private final JdbcTemplate jdbc;

    public AnalysisService(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    /** 一次性返回某城市的全部深度分析结果，供前端"PySpark 分析"面板消费 */
    public Map<String, Object> overview(String city) {
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("modelEval", jdbc.queryForList(
                "SELECT scope, model_name AS modelName, algorithm, rmse, r2, mae, " +
                "train_cnt AS trainCnt, test_cnt AS testCnt, feature_cnt AS featureCnt " +
                "FROM stat_model_eval"));
        r.put("featureWeights", jdbc.queryForList(
                "SELECT scope, feature, coefficient, rank_no AS rankNo " +
                "FROM stat_feature_weight ORDER BY rank_no"));
        r.put("clusters", jdbc.queryForList(
                "SELECT city, cluster_id AS clusterId, cluster_label AS clusterLabel, cnt, " +
                "avg_unit_price AS avgUnitPrice, avg_area AS avgArea, " +
                "avg_total_price AS avgTotalPrice FROM stat_price_cluster ORDER BY avg_unit_price"));
        r.put("correlations", jdbc.queryForList(
                "SELECT city, feature, target, pearson_r AS pearsonR, sample_cnt AS sampleCnt " +
                "FROM stat_correlation WHERE city IN (?, 'ALL') ORDER BY city, ABS(pearson_r) DESC",
                city));
        r.put("dispersion", jdbc.queryForList(
                "SELECT city, district, listing_cnt AS listingCnt, " +
                "avg_unit_price AS avgUnitPrice, std_unit_price AS stdUnitPrice, cv, " +
                "p25, p50, p75, min_unit_price AS minUnitPrice, max_unit_price AS maxUnitPrice " +
                "FROM stat_region_dispersion WHERE city = ? ORDER BY listing_cnt DESC LIMIT 20",
                city));
        r.put("outliers", jdbc.queryForList(
                "SELECT city, total_cnt AS totalCnt, outlier_cnt AS outlierCnt, " +
                "outlier_ratio AS outlierRatio, lower_bound AS lowerBound, upper_bound AS upperBound " +
                "FROM stat_outlier WHERE city = ?", city));
        r.put("predict", jdbc.queryForList(
                "SELECT city, month, predicted_unit_price AS predictedUnitPrice, " +
                "model_name AS modelName FROM stat_predict WHERE city = ? ORDER BY month", city));
        return r;
    }

    /** Spark MLlib 模型评估指标 */
    public List<Map<String, Object>> modelEval() {
        return jdbc.queryForList(
                "SELECT scope, model_name AS modelName, algorithm, rmse, r2, mae, " +
                "train_cnt AS trainCnt, test_cnt AS testCnt, feature_cnt AS featureCnt " +
                "FROM stat_model_eval");
    }

    /** 特征权重（标准化回归系数） */
    public List<Map<String, Object>> featureWeights() {
        return jdbc.queryForList(
                "SELECT scope, feature, coefficient, rank_no AS rankNo " +
                "FROM stat_feature_weight ORDER BY rank_no");
    }

    /** KMeans 价格分群 */
    public List<Map<String, Object>> clusters() {
        return jdbc.queryForList(
                "SELECT city, cluster_id AS clusterId, cluster_label AS clusterLabel, cnt, " +
                "avg_unit_price AS avgUnitPrice, avg_area AS avgArea, " +
                "avg_total_price AS avgTotalPrice FROM stat_price_cluster ORDER BY avg_unit_price");
    }

    /** Pearson 相关性（全量 + 指定城市） */
    public List<Map<String, Object>> correlations(String city) {
        return jdbc.queryForList(
                "SELECT city, feature, target, pearson_r AS pearsonR, sample_cnt AS sampleCnt " +
                "FROM stat_correlation WHERE city IN (?, 'ALL') ORDER BY city, ABS(pearson_r) DESC",
                city);
    }

    /** 区域单价离散度 / 分位数 */
    public List<Map<String, Object>> dispersion(String city) {
        return jdbc.queryForList(
                "SELECT city, district, listing_cnt AS listingCnt, " +
                "avg_unit_price AS avgUnitPrice, std_unit_price AS stdUnitPrice, cv, " +
                "p25, p50, p75, min_unit_price AS minUnitPrice, max_unit_price AS maxUnitPrice " +
                "FROM stat_region_dispersion WHERE city = ? ORDER BY listing_cnt DESC LIMIT 20",
                city);
    }

    /** IQR 异常检测 */
    public List<Map<String, Object>> outliers(String city) {
        return jdbc.queryForList(
                "SELECT city, total_cnt AS totalCnt, outlier_cnt AS outlierCnt, " +
                "outlier_ratio AS outlierRatio, lower_bound AS lowerBound, upper_bound AS upperBound " +
                "FROM stat_outlier WHERE city = ?", city);
    }
}
