namespace SampleApi.Services;

public interface IProductService
{
    IEnumerable<Product> GetAllProducts();
    Product? GetProductById(int id);
    Product CreateProduct(string name, decimal price);
    Product? UpdateProduct(int id, string name, decimal price);
    bool DeleteProduct(int id);
}

public class ProductService : IProductService
{
    private readonly List<Product> _products = new()
    {
        new Product { Id = 1, Name = "Laptop", Price = 999.99m, CreatedAt = DateTime.Now },
        new Product { Id = 2, Name = "Mouse", Price = 29.99m, CreatedAt = DateTime.Now },
        new Product { Id = 3, Name = "Keyboard", Price = 79.99m, CreatedAt = DateTime.Now }
    };

    private int _nextId = 4;

    public IEnumerable<Product> GetAllProducts()
    {
        return _products.Where(p => p.IsActive);
    }

    public Product? GetProductById(int id)
    {
        return _products.FirstOrDefault(p => p.Id == id && p.IsActive);
    }

    public Product CreateProduct(string name, decimal price)
    {
        var product = new Product
        {
            Id = _nextId++,
            Name = name,
            Price = price,
            CreatedAt = DateTime.Now,
            IsActive = true
        };
        _products.Add(product);
        return product;
    }

    public Product? UpdateProduct(int id, string name, decimal price)
    {
        var product = GetProductById(id);
        if (product == null) return null;
        
        product.Name = name;
        product.Price = price;
        return product;
    }

    public bool DeleteProduct(int id)
    {
        var product = GetProductById(id);
        if (product == null) return false;
        
        product.IsActive = false;
        return true;
    }
}
