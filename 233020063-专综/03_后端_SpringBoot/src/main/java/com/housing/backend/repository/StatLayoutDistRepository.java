package com.housing.backend.repository;

import com.housing.backend.entity.StatLayoutDist;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface StatLayoutDistRepository extends JpaRepository<StatLayoutDist, Long> {
    List<StatLayoutDist> findByCity(String city);
}
