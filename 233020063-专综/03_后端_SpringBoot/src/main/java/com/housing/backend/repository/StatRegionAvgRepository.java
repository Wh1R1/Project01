package com.housing.backend.repository;

import com.housing.backend.entity.StatRegionAvg;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface StatRegionAvgRepository extends JpaRepository<StatRegionAvg, Long> {
    List<StatRegionAvg> findByCityOrderByListingCntDesc(String city);
}
