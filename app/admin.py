from django.contrib import admin
from .models import Register, Product, Cart, Order, DeliveryAgent, Feedback, Machine, RentalBooking

# Register your models here.
admin.site.register(Register)
admin.site.register(Product)
admin.site.register(Cart)
admin.site.register(Order)
admin.site.register(DeliveryAgent)
admin.site.register(Feedback)
admin.site.register(Machine)
admin.site.register(RentalBooking)