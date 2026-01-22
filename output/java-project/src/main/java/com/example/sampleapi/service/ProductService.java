package com.example.sampleapi.service;

import com.example.sampleapi.model.Product;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.Collectors;

@Service
public class ProductService {

    private final List<Product> products = new ArrayList<>();
    private final AtomicInteger nextId = new AtomicInteger(4);

    public ProductService() {
        products.add(new Product(1, "Laptop", new BigDecimal("999.99"), LocalDateTime.now(), true));
        products.add(new Product(2, "Mouse", new BigDecimal("29.99"), LocalDateTime.now(), true));
        products.add(new Product(3, "Keyboard", new BigDecimal("79.99"), LocalDateTime.now(), true));
    }

    public List<Product> getAllProducts() {
        return products.stream()
                .filter(Product::isActive)
                .collect(Collectors.toList());
    }

    public Optional<Product> getProductById(int id) {
        return products.stream()
                .filter(p -> p.getId() == id && p.isActive())
                .findFirst();
    }

    public Product createProduct(String name, BigDecimal price) {
        Product product = new Product(
            nextId.getAndIncrement(),
            name,
            price,
            LocalDateTime.now(),
            true
        );
        products.add(product);
        return product;
    }

    public Optional<Product> updateProduct(int id, String name, BigDecimal price) {
        return getProductById(id)
                .map(product -> {
                    product.setName(name);
                    product.setPrice(price);
                    return product;
                });
    }

    public boolean deleteProduct(int id) {
        Optional<Product> productOptional = getProductById(id);
        productOptional.ifPresent(product -> product.setActive(false));
        return productOptional.isPresent();
    }
}