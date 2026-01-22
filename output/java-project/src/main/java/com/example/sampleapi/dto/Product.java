package com.example.sampleapi.dto;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import lombok.Data;
import lombok.Getter;
import lombok.Setter;

/**
 * Represents a product in the system.
 * This is a Data Transfer Object (DTO).
 */
@Data
public class Product {
    private int id;
    private String name = "";
    private BigDecimal price;
    private LocalDateTime createdAt;
    private boolean isActive = true;
}

/**
 * Represents a weather forecast.
 * This is a Data Transfer Object (DTO).
 */
@Getter
@Setter
class WeatherForecast {
    private LocalDate date;
    private int temperatureC;
    private String city = "";
    private String summary = "";

    public int getTemperatureF() {
        return 32 + (int) (getTemperatureC() / 0.5556);
    }
}