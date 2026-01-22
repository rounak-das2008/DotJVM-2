package com.example.sampleapi.service;

import com.example.sampleapi.model.WeatherForecast;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.Random;
import java.util.stream.IntStream;

@Service
public class WeatherService {

    private static final String[] SUMMARIES = new String[]{
        "Freezing", "Bracing", "Chilly", "Cool", "Mild", "Warm", "Balmy", "Hot", "Sweltering", "Scorching"
    };

    private final List<WeatherForecast> forecasts;

    public WeatherService() {
        Random rng = new Random();
        String[] cities = new String[]{"London", "Paris", "Tokyo", "New York", "Sydney"};
        
        // Using .toList() which is available from Java 16+
        this.forecasts = IntStream.range(0, 5)
            .mapToObj(index -> {
                WeatherForecast forecast = new WeatherForecast();
                forecast.setDate(LocalDate.now().plusDays(index + 1));
                forecast.setTemperatureC(rng.nextInt(-20, 55));
                forecast.setCity(cities[index]);
                forecast.setSummary(SUMMARIES[rng.nextInt(SUMMARIES.length)]);
                return forecast;
            })
            .toList();
    }

    public List<WeatherForecast> getForecasts() {
        return this.forecasts;
    }

    public Optional<WeatherForecast> getForecastByCity(String city) {
        return this.forecasts.stream()
            .filter(f -> f.getCity().equalsIgnoreCase(city))
            .findFirst();
    }
}