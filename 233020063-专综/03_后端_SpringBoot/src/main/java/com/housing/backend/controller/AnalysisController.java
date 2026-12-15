package com.housing.backend.controller;

import com.housing.backend.dto.ApiResponse;
import com.housing.backend.service.AnalysisService;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/**
 * PySpark 深度分析结果接口。
 * 数据来源为 Spark 离线作业 analysis_job.py 产出的统计表，
 * 接口层仅做查询编排，不承担计算。
 */
@RestController
@RequestMapping("/api/analysis")
@CrossOrigin(origins = "*", allowCredentials = "false")
public class AnalysisController {

    private final AnalysisService service;

    public AnalysisController(AnalysisService service) {
        this.service = service;
    }

    /** GET /api/analysis/overview?city=成都 —— 一次返回全部深度分析结果 */
    @GetMapping("/overview")
    public ApiResponse<Map<String, Object>> overview(
            @RequestParam(required = false, defaultValue = "成都") String city) {
        return ApiResponse.success(service.overview(city));
    }

    /** GET /api/analysis/model-eval —— Spark MLlib 回归模型评估 */
    @GetMapping("/model-eval")
    public ApiResponse<List<Map<String, Object>>> modelEval() {
        return ApiResponse.success(service.modelEval());
    }

    /** GET /api/analysis/feature-weights —— 特征影响权重 */
    @GetMapping("/feature-weights")
    public ApiResponse<List<Map<String, Object>>> featureWeights() {
        return ApiResponse.success(service.featureWeights());
    }

    /** GET /api/analysis/clusters —— KMeans 价格分群 */
    @GetMapping("/clusters")
    public ApiResponse<List<Map<String, Object>>> clusters() {
        return ApiResponse.success(service.clusters());
    }

    /** GET /api/analysis/correlations?city=成都 —— Pearson 相关性 */
    @GetMapping("/correlations")
    public ApiResponse<List<Map<String, Object>>> correlations(
            @RequestParam(required = false, defaultValue = "成都") String city) {
        return ApiResponse.success(service.correlations(city));
    }

    /** GET /api/analysis/dispersion?city=成都 —— 区域离散度与分位数 */
    @GetMapping("/dispersion")
    public ApiResponse<List<Map<String, Object>>> dispersion(
            @RequestParam(required = false, defaultValue = "成都") String city) {
        return ApiResponse.success(service.dispersion(city));
    }

    /** GET /api/analysis/outliers?city=成都 —— IQR 异常检测 */
    @GetMapping("/outliers")
    public ApiResponse<List<Map<String, Object>>> outliers(
            @RequestParam(required = false, defaultValue = "成都") String city) {
        return ApiResponse.success(service.outliers(city));
    }
}
