package com.housing.backend.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;
import java.time.LocalDate;

@Entity
@Table(name = "house_listing", indexes = {
        @Index(name = "idx_hl_district", columnList = "district"),
        @Index(name = "idx_hl_city", columnList = "city")
})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class HouseListing {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "community")
    private String community;

    @Column(name = "district")
    private String district;

    @Column(name = "biz_circle")
    private String bizCircle;

    @Column(name = "layout")
    private String layout;

    @Column(name = "area", precision = 8, scale = 2)
    private BigDecimal area;

    @Column(name = "orientation")
    private String orientation;

    @Column(name = "floor_level")
    private String floorLevel;

    @Column(name = "total_price", precision = 12, scale = 2)
    private BigDecimal totalPrice;

    @Column(name = "unit_price", precision = 12, scale = 2)
    private BigDecimal unitPrice;

    @Column(name = "listing_date")
    private LocalDate listingDate;

    @Column(name = "city")
    private String city;

    @Column(name = "source")
    private String source;

    @Column(name = "etl_batch")
    private String etlBatch;

    @Column(name = "title")
    private String title;

    @Column(name = "image_url")
    private String imageUrl;

    @Column(name = "detail_url")
    private String detailUrl;

    @Column(name = "favorite_count")
    private Integer favoriteCount;

    @Column(name = "view_count")
    private Integer viewCount;
}
