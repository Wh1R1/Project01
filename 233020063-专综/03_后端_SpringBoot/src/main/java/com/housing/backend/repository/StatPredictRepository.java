package com.housing.backend.repository;

import com.housing.backend.entity.StatPredict;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface StatPredictRepository extends JpaRepository<StatPredict, Long> {
    List<StatPredict> findByCityOrderByMonthAsc(String city);
}
