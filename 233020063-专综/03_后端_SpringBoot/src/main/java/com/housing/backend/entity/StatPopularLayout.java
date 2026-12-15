package com.housing.backend.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

@Entity
@Table(name = "stat_popular_layout")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class StatPopularLayout {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "city")
    private String city;

    @Column(name = "layout")
    private String layout;

    @Column(name = "listing_cnt")
    private Long listingCnt;

    @Column(name = "favorite_count")
    private Long favoriteCount;

    @Column(name = "avg_unit_price")
    private BigDecimal avgUnitPrice;

    @Column(name = "rank_type")
    private String rankType;
}
