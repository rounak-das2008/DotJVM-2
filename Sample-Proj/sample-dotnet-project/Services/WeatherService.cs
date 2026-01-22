namespace SampleApi.Services;

public interface IWeatherService
{
    IEnumerable<WeatherForecast> GetForecasts();
    WeatherForecast? GetForecastByCity(string city);
}

public class WeatherService : IWeatherService
{
    private static readonly string[] Summaries = new[]
    {
        "Freezing", "Bracing", "Chilly", "Cool", "Mild", "Warm", "Balmy", "Hot", "Sweltering", "Scorching"
    };

    private readonly List<WeatherForecast> _forecasts;

    public WeatherService()
    {
        var rng = new Random();
        _forecasts = Enumerable.Range(1, 5).Select(index => new WeatherForecast
        {
            Date = DateTime.Now.AddDays(index),
            TemperatureC = rng.Next(-20, 55),
            City = new[] { "London", "Paris", "Tokyo", "New York", "Sydney" }[index - 1],
            Summary = Summaries[rng.Next(Summaries.Length)]
        }).ToList();
    }

    public IEnumerable<WeatherForecast> GetForecasts()
    {
        return _forecasts;
    }

    public WeatherForecast? GetForecastByCity(string city)
    {
        return _forecasts.FirstOrDefault(f => 
            f.City.Equals(city, StringComparison.OrdinalIgnoreCase));
    }
}
