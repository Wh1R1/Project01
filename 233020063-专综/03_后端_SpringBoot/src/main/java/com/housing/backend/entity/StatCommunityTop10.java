package com.housing.backend.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

@Entity
@Table(name = "stat_community_top10")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class StatCommunityTop10 {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "city")
    private String city;

    @Column(name = "community")
    private String community;

    @Column(name = "district")
    private String district;

    @Column(name = "listing_cnt")
    private Long listingCnt;

    @Column(name = "avg_unit_price", precision = 12, scale = 2)
    private BigDecimal avgUnitPrice;

    /** 该小区代表房源封面图（供前端 hover 展示） */
    @Column(name = "image_url", length = 512)
    private String imageUrl;
}
