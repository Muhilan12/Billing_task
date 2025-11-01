from django.db import models


class Product(models.Model):
    product_id = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=120)
    stock = models.IntegerField(default=0)
    unit_price = models.FloatField(default=0.0)
    tax_percentage = models.FloatField(default=0.0)

    def __str__(self):
        return f"{self.name} ({self.product_id})"


class Customer(models.Model):
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.email


class Purchase(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    total_price_without_tax = models.FloatField()  
    total_tax = models.FloatField()
    net_price = models.FloatField()  
    rounded_net_price = models.FloatField()  
    paid_amount = models.FloatField()
    balance_amount = models.FloatField()  
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Purchase #{self.id} - {self.customer.email}"


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.IntegerField()
    unit_price = models.FloatField()  
    tax_percentage = models.FloatField()
    subtotal_without_tax = models.FloatField() 
    tax_amount = models.FloatField()
    total_price = models.FloatField()  


class Denomination(models.Model):
    value = models.IntegerField(unique=True)  
    count_available = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.value} x {self.count_available}"
