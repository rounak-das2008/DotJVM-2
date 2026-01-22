package com.example.sampleapi.controller;

import com.example.sampleapi.model.WeatherForecast;
import com.example.sampleapi.service.WeatherService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/weather")
public class WeatherController {

    private final WeatherService weatherService;

    @Autowired
    public WeatherController(WeatherService weatherService) {
        this.weatherService = weatherService;
    }

    @GetMapping
    public ResponseEntity<List<WeatherForecast>> getForecasts() {
        return ResponseEntity.ok(weatherService.getForecasts());
    }

    @GetMapping("/{city}")
    public ResponseEntity<WeatherForecast> getByCity(@PathVariable String city) {
        WeatherForecast forecast = weatherService.getForecastByCity(city);
        if (forecast == null) {
            return ResponseEntity.notFound().build();
        }
        return ResponseEntity.ok(forecast);
    }
}