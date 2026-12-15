package com.housing.backend.repository;

import com.housing.backend.entity.HouseListing;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.math.BigDecimal;
import java.util.List;

public interface HouseListingRepository extends JpaRepository<HouseListing, Long>,
        JpaSpecificationExecutor<HouseListing> {

    /**
     * 房源明细筛选：城市必填，其余条件可选（null 表示不限制）。
     * 面积区间用 minArea/maxArea 控制。
     */
    @Query("""
           SELECT h FROM HouseListing h
           WHERE h.city = :city
             AND (:district IS NULL OR h.district = :district)
             AND (:layout IS NULL OR h.layout = :layout)
             AND (:minArea IS NULL OR h.area >= :minArea)
             AND (:maxArea IS NULL OR h.area <= :maxArea)
           """)
    Page<HouseListing> search(@Param("city") String city,
                             @Param("district") String district,
                             @Param("layout") String layout,
                             @Param("minArea") BigDecimal minArea,
                             @Param("maxArea") BigDecimal maxArea,
                             Pageable pageable);

    /** 去重城市清单（供前端城市下拉） */
    @Query("SELECT DISTINCT h.city FROM HouseListing h ORDER BY h.city")
    List<String> findDistinctCity();
}
