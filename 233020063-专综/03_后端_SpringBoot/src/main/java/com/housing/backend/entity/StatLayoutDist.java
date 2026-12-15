package com.housing.backend.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

@Entity
@Table(name = "stat_layout_dist")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class StatLayoutDist {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "city")
    private String city;

    @Column(name = "layout")
    private String layout;

    @Column(name = "cnt")
    private Long cnt;

    @Column(name = "avg_unit_price", precision = 12, scale = 2)
    private BigDecimal avgUnitPrice;
}
