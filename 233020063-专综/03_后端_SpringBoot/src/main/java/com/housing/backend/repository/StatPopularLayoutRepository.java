package com.housing.backend.repository;

import com.housing.backend.entity.StatPopularLayout;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface StatPopularLayoutRepository extends JpaRepository<StatPopularLayout, Long> {

    @Query("SELECT p FROM StatPopularLayout p WHERE p.city = :city ORDER BY p.favoriteCount DESC, p.listingCnt DESC")
    Optional<StatPopularLayout> findTopByCity(@Param("city") String city);
}
