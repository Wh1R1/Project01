package com.housing.backend.repository;

import com.housing.backend.entity.StatAreaBucket;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface StatAreaBucketRepository extends JpaRepository<StatAreaBucket, Long> {
    List<StatAreaBucket> findByCity(String city);
}
