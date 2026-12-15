package com.housing.backend.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

@Entity
@Table(name = "stat_region_avg")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class StatRegionAvg {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "city")
    private String city;

    @Column(name = "district")
    private String district;

    @Column(name = "avg_unit_price", precision = 12, scale = 2)
    private BigDecimal avgUnitPrice;

    @Column(name = "avg_total_price", precision = 12, scale = 2)
    private BigDecimal avgTotalPrice;

    @Column(name = "listing_cnt")
    private Long listingCnt;
}
