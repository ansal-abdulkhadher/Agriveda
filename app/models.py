from django.db import models

# 1. USER REGISTRATION
class Register(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)  # Changed to CharField for proper format
    password = models.CharField(max_length=100)
    address = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.name

# 2. PRODUCT MANAGEMENT (Unified Table)
class Product(models.Model):
    CATEGORY_CHOICES = [
        ('Pesticide', 'Pesticide'),
        ('Fertilizer', 'Fertilizer'),
        ('Tool', 'Tool / Machine'),
        ('Seed', 'Seeds'),
        ('Crop', 'Crop'),
        ('Vegetable', 'Vegetable'),
        ('Fruit', 'Fruit'),
        ('Other', 'Other'),
    ]

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    price = models.DecimalField(max_digits=10, decimal_places=2) # Accurate for money
    description = models.TextField(blank=True, null=True)
    pic = models.ImageField(upload_to='products/', null=True, blank=True)
    stock = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

# 3. SHOPPING CART
class Cart(models.Model):
    user = models.ForeignKey(Register, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    
    @property
    def total_cost(self):
        return self.quantity * self.product.price

# 4. ORDER SYSTEM
class Order(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Out for Delivery', 'Out for Delivery'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(Register, on_delete=models.CASCADE)
    order_id = models.CharField(max_length=100, unique=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    assigned_agent = models.ForeignKey('DeliveryAgent', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Order #{self.order_id}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

# 5. RENTAL & LOGISTICS
class Machine(models.Model):
    name = models.CharField(max_length=100)
    features = models.TextField()
    rent_per_day = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='rentals/', null=True, blank=True)
    contact_person = models.CharField(max_length=15)
    available = models.BooleanField(default=True)

class RentalBooking(models.Model):
    user = models.ForeignKey(Register, on_delete=models.CASCADE)
    machine = models.ForeignKey(Machine, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    total_rent = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='Pending')

class DeliveryAgent(models.Model):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class Feedback(models.Model):
    email = models.EmailField()
    rating = models.PositiveIntegerField() 
    comments = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)