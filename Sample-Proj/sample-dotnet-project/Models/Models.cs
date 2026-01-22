namespace SampleApi.Models;

public class Product
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public decimal Price { get; set; }
    public DateTime CreatedAt { get; set; }
    public bool IsActive { get; set; } = true;
}

public class WeatherForecast
{
    public DateTime Date { get; set; }
    public int TemperatureC { get; set; }
    public string City { get; set; } = string.Empty;
    public string Summary { get; set; } = string.Empty;
    
    public int TemperatureF => 32 + (int)(TemperatureC / 0.5556);
}
