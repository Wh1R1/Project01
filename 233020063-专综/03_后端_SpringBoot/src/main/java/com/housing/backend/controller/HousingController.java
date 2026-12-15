package com.housing.backend.controller;

import com.housing.backend.dto.ApiResponse;
import com.housing.backend.entity.*;
import com.housing.backend.service.HousingService;
import org.springframework.data.domain.Page;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
@CrossOrigin(origins = "*", allowCredentials = "false")
public class HousingController {

    private final HousingService service;

    public HousingController(HousingService service) {
        this.service = service;
    }

    /** GET /api/region/avg-price?city=成都（city 可选，默认成都） */
    @GetMapping("/region/avg-price")
    public ApiResponse<List<StatRegionAvg>> regionAvgPrice(
            @RequestParam(required = false, defaultValue = "成都") String city) {
        return ApiResponse.success(service.regionAvgPrice(city));
    }

    /** GET /api/layout/distribution?city=成都&district=高新区 */
    @GetMapping("/layout/distribution")
    public ApiResponse<Map<String, Object>> layoutDistribution(
            @RequestParam(required = false, defaultValue = "成都") String city,
            @RequestParam(required = false) String district) {
        return ApiResponse.success(service.layoutDistribution(city, district));
    }

    /** GET /api/community/top10?city=成都&district=高新区 */
    @GetMapping("/community/top10")
    public ApiResponse<List<StatCommunityTop10>> communityTop10(
            @RequestParam(required = false, defaultValue = "成都") String city,
            @RequestParam(required = false) String district) {
        return ApiResponse.success(service.communityTop10(city, district));
    }

    /** GET /api/trend/monthly?city=成都&months=6 */
    @GetMapping("/trend/monthly")
    public ApiResponse<List<StatMonthlyTrend>> monthlyTrend(
            @RequestParam(required = false, defaultValue = "成都") String city,
            @RequestParam(defaultValue = "6") int months) {
        return ApiResponse.success(service.monthlyTrend(city, months));
    }

    /** GET /api/houses?city=成都&district=&layout=&minArea=&maxArea=&page=0&size=20 */
    @GetMapping("/houses")
    public ApiResponse<Page<HouseListing>> houses(
            @RequestParam(required = false, defaultValue = "成都") String city,
            @RequestParam(required = false) String district,
            @RequestParam(required = false) String layout,
            @RequestParam(required = false) BigDecimal minArea,
            @RequestParam(required = false) BigDecimal maxArea,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size) {
        return ApiResponse.success(service.houses(city, district, layout, minArea, maxArea, page, size));
    }

    /** GET /api/predict/price?city=成都 （可选模块） */
    @GetMapping("/predict/price")
    public ApiResponse<List<StatPredict>> predictPrice(
            @RequestParam(required = false, defaultValue = "成都") String city) {
        return ApiResponse.success(service.predictPrice(city));
    }

    /** GET /api/layout/popular?city=成都 返回该市最受关注的户型 */
    @GetMapping("/layout/popular")
    public ApiResponse<StatPopularLayout> popularLayout(
            @RequestParam(required = false, defaultValue = "成都") String city) {
        return ApiResponse.success(service.popularLayout(city));
    }

    /** GET /api/cities 返回数据库中已有数据的城市清单（供前端城市下拉动态生成） */
    @GetMapping("/cities")
    public ApiResponse<List<String>> cities() {
        return ApiResponse.success(service.listCities());
    }
}
