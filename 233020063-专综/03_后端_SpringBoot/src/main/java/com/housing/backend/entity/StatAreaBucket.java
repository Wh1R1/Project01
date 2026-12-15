package com.housing.backend.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

@Entity
@Table(name = "stat_area_bucket")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class StatAreaBucket {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "city")
    private String city;

    @Column(name = "area_bucket")
    private String areaBucket;

    @Column(name = "cnt")
    private Long cnt;

    @Column(name = "avg_unit_price", precision = 12, scale = 2)
    private BigDecimal avgUnitPrice;
}
