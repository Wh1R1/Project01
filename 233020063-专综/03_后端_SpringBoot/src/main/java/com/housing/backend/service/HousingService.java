package com.housing.backend.service;

import com.housing.backend.entity.*;
import com.housing.backend.repository.*;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.util.*;
import java.util.stream.Collectors;

@Service
public class HousingService {

    private final HouseListingRepository houseRepo;
    private final StatRegionAvgRepository regionAvgRepo;
    private final StatLayoutDistRepository layoutDistRepo;
    private final StatAreaBucketRepository areaBucketRepo;
    private final StatCommunityTop10Repository communityTop10Repo;
    private final StatMonthlyTrendRepository monthlyTrendRepo;
    private final StatPredictRepository predictRepo;
    private final StatPopularLayoutRepository popularLayoutRepo;

    public HousingService(HouseListingRepository houseRepo,
                          StatRegionAvgRepository regionAvgRepo,
                          StatLayoutDistRepository layoutDistRepo,
                          StatAreaBucketRepository areaBucketRepo,
                          StatCommunityTop10Repository communityTop10Repo,
                          StatMonthlyTrendRepository monthlyTrendRepo,
                          StatPredictRepository predictRepo,
                          StatPopularLayoutRepository popularLayoutRepo) {
        this.houseRepo = houseRepo;
        this.regionAvgRepo = regionAvgRepo;
        this.layoutDistRepo = layoutDistRepo;
        this.areaBucketRepo = areaBucketRepo;
        this.communityTop10Repo = communityTop10Repo;
        this.monthlyTrendRepo = monthlyTrendRepo;
        this.predictRepo = predictRepo;
        this.popularLayoutRepo = popularLayoutRepo;
    }

    /** 区域均价热力图 */
    public List<StatRegionAvg> regionAvgPrice(String city) {
        return regionAvgRepo.findByCityOrderByListingCntDesc(city);
    }

    /** 户型分布 + 面积分段分布 */
    public Map<String, Object> layoutDistribution(String city, String district) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("layoutDist", layoutDistRepo.findByCity(city));
        result.put("areaBucket", areaBucketRepo.findByCity(city));
        return result;
    }

    /** 小区均价排行 Top10 */
    public List<StatCommunityTop10> communityTop10(String city, String district) {
        return communityTop10Repo.top10(city, district);
    }

    /** 月度价格走势（取最近 months 个月，按时间升序） */
    public List<StatMonthlyTrend> monthlyTrend(String city, int months) {
        int n = months <= 0 ? 6 : months;
        List<StatMonthlyTrend> desc = monthlyTrendRepo.findByCityDesc(city);
        List<StatMonthlyTrend> recent = desc.stream().limit(n).collect(Collectors.toList());
        Collections.reverse(recent);
        return recent;
    }

    /** 房源明细（筛选 + 分页） */
    public Page<HouseListing> houses(String city, String district, String layout,
                                     BigDecimal minArea, BigDecimal maxArea, int page, int size) {
        int p = Math.max(page, 0);
        int s = (size <= 0 || size > 200) ? 20 : size;
        Pageable pageable = PageRequest.of(p, s);
        return houseRepo.search(city, district, layout, minArea, maxArea, pageable);
    }

    /** 预测走势（可选模块） */
    public List<StatPredict> predictPrice(String city) {
        return predictRepo.findByCityOrderByMonthAsc(city);
    }

    /** 最受欢迎户型（按关注量） */
    public StatPopularLayout popularLayout(String city) {
        return popularLayoutRepo.findTopByCity(city).orElse(null);
    }

    /** 城市清单（供前端城市下拉） */
    public List<String> listCities() {
        return houseRepo.findDistinctCity();
    }
}
