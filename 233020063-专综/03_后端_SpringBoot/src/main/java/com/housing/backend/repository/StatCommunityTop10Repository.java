package com.housing.backend.repository;

import com.housing.backend.entity.StatCommunityTop10;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;

public interface StatCommunityTop10Repository extends JpaRepository<StatCommunityTop10, Long> {

    @Query("SELECT c FROM StatCommunityTop10 c WHERE c.city = :city " +
           "AND (:district IS NULL OR c.district = :district) " +
           "ORDER BY c.listingCnt DESC")
    List<StatCommunityTop10> top10(@Param("city") String city,
                                   @Param("district") String district);
}
