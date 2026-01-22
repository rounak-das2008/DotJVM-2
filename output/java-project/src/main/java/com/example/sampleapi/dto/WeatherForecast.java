package com.example.sampleapi.dto;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class Product {
    private int id;
    private String name = "";
    private BigDecimal price;
    private LocalDateTime createdAt;
    private boolean isActive = true;
}

@Data
@NoArgsConstructor
@AllArgsConstructor
class WeatherForecast {
    private LocalDate date;
    private int temperatureC;
    private String city = "";
    private String summary = "";

    public int getTemperatureF() {
        return 32 + (int) (getTemperatureC() / 0.5556);
    }
}