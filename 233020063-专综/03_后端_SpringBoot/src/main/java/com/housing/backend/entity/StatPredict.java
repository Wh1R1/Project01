package com.housing.backend.entity;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

@Entity
@Table(name = "stat_predict")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class StatPredict {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "city")
    private String city;

    @Column(name = "month")
    private String month;   // 格式 yyyy-MM（预测月）

    @Column(name = "predicted_unit_price", precision = 12, scale = 2)
    private BigDecimal predictedUnitPrice;
}
