package com.housing.backend.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

@Entity
@Table(name = "stat_monthly_trend")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class StatMonthlyTrend {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "city")
    private String city;

    @Column(name = "month")
    private String month;   // 格式 yyyy-MM

    @Column(name = "avg_unit_price", precision = 12, scale = 2)
    private BigDecimal avgUnitPrice;

    @Column(name = "listing_cnt")
    private Long listingCnt;
}
