package com.housing.backend.repository;

import com.housing.backend.entity.StatMonthlyTrend;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;

public interface StatMonthlyTrendRepository extends JpaRepository<StatMonthlyTrend, Long> {

    @Query("SELECT t FROM StatMonthlyTrend t WHERE t.city = :city ORDER BY t.month DESC")
    List<StatMonthlyTrend> findByCityDesc(@Param("city") String city);
}
