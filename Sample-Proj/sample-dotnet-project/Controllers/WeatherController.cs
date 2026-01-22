using Microsoft.AspNetCore.Mvc;

namespace SampleApi.Controllers;

[ApiController]
[Route("api/[controller]")]
public class WeatherController : ControllerBase
{
    private readonly IWeatherService _weatherService;

    public WeatherController(IWeatherService weatherService)
    {
        _weatherService = weatherService;
    }

    [HttpGet]
    public ActionResult<IEnumerable<WeatherForecast>> GetForecasts()
    {
        return Ok(_weatherService.GetForecasts());
    }

    [HttpGet("{city}")]
    public ActionResult<WeatherForecast> GetByCity(string city)
    {
        var forecast = _weatherService.GetForecastByCity(city);
        if (forecast == null)
        {
            return NotFound();
        }
        return Ok(forecast);
    }
}
