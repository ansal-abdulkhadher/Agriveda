import os
import json
import base64
import numpy as np
import io
import requests
import razorpay
from datetime import datetime
from PIL import Image
from django.db.models import Q

from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Sum

# --- IMPORT TENSORFLOW & KERAS ---
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import img_to_array

# --- IMPORT YOUR MODELS ---
from .models import (
    Register, Product, Cart, Order, OrderItem, 
    Machine, RentalBooking, DeliveryAgent, Feedback
)

# ReportLab Imports for PDF
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

# ==========================================
# 1. AI CAMERA FUNCTION 
# ==========================================

MODEL_PATH = os.path.join(settings.BASE_DIR, 'app', 'agriveda_legacy.h5')
print(f"Loading Model from: {MODEL_PATH}")

try:
    local_model = load_model(MODEL_PATH, compile=False)
    print("✅ Agriveda Model Loaded Successfully!")
except Exception as e:
    print(f"❌ Model Error: {e}")
    local_model = None

# CLASS NAMES 
CLASS_NAMES = [
    'Background', 
    'Eggplant_Healthy', 
    'Eggplant_Mosaic_Virus', 
    'Grape___Leaf_blight',
    'Grape___healthy', 
    'Mango_Anthracnose', 
    'Mango_Bacterial Canker', 
    'Mango_Die Back', 
    'Mango_Healthy', 
    'Mango_Powdery Mildew', 
    'Tomato___Bacterial_spot', 
    'Tomato___Early_blight', 
    'Tomato___Tomato_mosaic_virus', 
    'Tomato___healthy', 
    'rice_brown_spot', 
    'rice_healthy'
]

def camera_live(request):
    if request.method == 'POST':
        try:
            image_data = request.POST.get('image')
            if not image_data:
                return JsonResponse({'error': 'No image received'}, status=400)

            # 1. Decode Image
            format, imgstr = image_data.split(';base64,') 
            img_bytes = base64.b64decode(imgstr)
            
            # 2. Convert to PIL Image
            img = Image.open(io.BytesIO(img_bytes))
            
            # 3. Preprocess 
            target_size = (224, 224) 
            img = img.resize(target_size)
            
            # Convert to Array
            # ⚠️ FIX: REMOVED "/ 255.0"
            # The model has a Rescaling layer, so we must pass raw 0-255 values!
            img_array = img_to_array(img)
            img_array = np.expand_dims(img_array, axis=0)

            # 4. Predict
            if local_model:
                predictions = local_model.predict(img_array)
                confidence = np.max(predictions) * 100
                predicted_class_index = np.argmax(predictions)
                
                # Debug Print
                print(f"🔍 Prediction Index: {predicted_class_index} | Confidence: {confidence:.2f}%")

                # Get Name
                if predicted_class_index < len(CLASS_NAMES):
                    predicted_class = CLASS_NAMES[predicted_class_index]
                else:
                    predicted_class = "Unknown"

                # Cleanup Name
                display_name = predicted_class.replace('___', ' ').replace('_', ' ').strip()
                
                # Logic for "Background" (Still keep this safety check)
                if "Background" in predicted_class:
                    return JsonResponse({
                        'success': True,
                        'result': {
                            'is_plant': False,
                            'plant': "Unknown",
                            'disease': "Not a plant",
                            'confidence': round(confidence, 2),
                            'remedy': "Please scan a valid crop leaf."
                        }
                    })

                # Remedy Logic
                remedy = "Consult an agricultural expert."
                if "healthy" in display_name.lower():
                    remedy = "Your crop looks healthy! Keep maintaining good care."
                else:
                    remedy = f"Detected {display_name}. We recommend checking our shop for suitable pesticides."

                return JsonResponse({
                    'success': True,
                    'result': {
                        'is_plant': True,
                        'plant': display_name.split(' ')[0], 
                        'disease': display_name,
                        'confidence': round(confidence, 2),
                        'remedy': remedy
                    }
                })
            else:
                return JsonResponse({'error': 'Model failed to load.'}, status=500)

        except Exception as e:
            print(f"Prediction Error: {e}")
            return JsonResponse({'error': str(e)}, status=500)

    return render(request, "camera.html")

# ==========================================
# 2. AUTHENTICATION & OTHER VIEWS
# ==========================================
def index(request): return render(request, 'index.html')
def index1(request): return render(request, 'index1.html')

def home(request):
    if 'email' not in request.session: return redirect('login')
    return render(request, 'home.html')

def register(request):
    if request.method == 'POST':
        if Register.objects.filter(email=request.POST.get('email')).exists():
            return HttpResponse("<script>alert('Email exists'); window.location.href='/register/'; </script>")
        
        Register.objects.create(
            name=request.POST.get('name'), 
            email=request.POST.get('email'), 
            phone=request.POST.get('phone'), 
            password=request.POST.get('password')
        )
        return redirect('login')
    return render(request, 'register.html')

def login(request):
    if request.method == 'POST':
        try:
            Register.objects.get(email=request.POST.get('email'), password=request.POST.get('password'))
            request.session['email'] = request.POST.get('email')
            return HttpResponse("<script>alert('Success');window.location.href='/home/';</script>")
        except:
            return HttpResponse("<script>alert('Invalid Credentials');window.location.href='/login/';</script>")
    return render(request, 'login.html')

def logout(request):
    request.session.flush()
    return redirect('index')

def profile(request):
    if 'email' in request.session:
        return render(request, 'profile.html', {'user': Register.objects.get(email=request.session['email'])})
    return redirect('login')

def edit(request):
    if 'email' in request.session:
        edt = Register.objects.get(email=request.session['email'])
        if request.method == 'POST':
            edt.name = request.POST.get('name')
            edt.phone = request.POST.get('phone')
            edt.password = request.POST.get('password')
            edt.save()
            return redirect('profile')
        return render(request, 'edit.html', {'edt': edt})
    return redirect('login')

# --- Feedback ---
def feedback_view(request):
    email = request.session.get('email')
    if not email: return redirect('login')
    
    user = Register.objects.get(email=email)
    user_feedbacks = Feedback.objects.filter(email=email)
    
    if request.method == 'POST':
        # FIX: Removed the 'user=user' line to match your database model
        Feedback.objects.create(
            email=email, 
            rating=request.POST.get('rating'), 
            comments=request.POST.get('comments')
        )
        return HttpResponse("<script>alert('Feedback added successfully!');window.location.href='/home/';</script>")
        
    return render(request, 'feedback.html', {'user': user, 'user_feedbacks': user_feedbacks})
    
def view_feedback(request):
    email = request.session.get('email')
    return render(request, 'view_feedback.html', {'user_feedbacks': Feedback.objects.filter(email=email)})

# ==========================================
# 3. PRODUCTS 
# ==========================================
def add_essentials(request):
    if request.method == 'POST':
        Product.objects.create(
            name=request.POST.get('product_Name'), 
            category="Other", 
            price=request.POST.get('price'), 
            description=request.POST.get('des'), 
            pic=request.FILES.get('pic'), 
            stock=request.POST.get('stock')
        )
        return redirect('admindash')
    return render(request, 'addproduct.html')

def addpesti(request):
    if request.method == 'POST':
        Product.objects.create(
            name=request.POST.get('product_Name'), 
            category=request.POST.get('category'), 
            price=request.POST.get('price'), 
            description=request.POST.get('des'), 
            pic=request.FILES.get('pic'), 
            stock=request.POST.get('stock')
        )
        return redirect('admindash')
    return render(request, 'addpesti.html')

def llist(request):
    products = Product.objects.filter(name__icontains=request.GET.get('search', ''))
    if request.GET.get('category'): products = products.filter(category=request.GET.get('category'))
    return render(request, 'list.html', {'products': products})

def pllist(request):
    products = Product.objects.filter(name__icontains=request.GET.get('search', ''))
    if request.GET.get('category'): products = products.filter(category=request.GET.get('category'))
    return render(request, 'plist.html', {'products': products})

def my_products(request):
    return render(request, "my_products.html", {"products": Product.objects.all()})

def edit_product(request, id):
    p = get_object_or_404(Product, id=id)
    if request.method == "POST":
        p.name = request.POST.get('name')
        p.category = request.POST.get('category')
        p.price = request.POST.get('price')
        p.description = request.POST.get('des')
        p.stock = request.POST.get('stock')
        if request.FILES.get('pic'): p.pic = request.FILES['pic']
        p.save()
        return redirect('myproducts')
    return render(request, "edit_product.html", {'product': p})

def delete_product(request, id):
    get_object_or_404(Product, id=id).delete()
    return redirect('myproducts')

# ==========================================
# 4. CART & PAYMENTS
# ==========================================
def add_cart(request, id):
    if 'email' not in request.session: return redirect('login')
    
    user = Register.objects.get(email=request.session['email'])
    prd = get_object_or_404(Product, id=id)

    if request.method == 'POST':
        qty = int(request.POST.get('quantity', 1))
        
        cart_item, created = Cart.objects.get_or_create(user=user, product=prd)
        if not created:
            cart_item.quantity = qty 
        else:
            cart_item.quantity = qty
        
        cart_item.save()
        return redirect('cartlist')

    return render(request, 'add_cart.html', {'prd': prd})

def cartlist(request):
    if 'email' not in request.session: return redirect('login')
    user = Register.objects.get(email=request.session['email'])
    items = Cart.objects.filter(user=user)
    
    grand_total = sum(item.total_cost for item in items)
    
    return render(request, "cartlist.html", {"cart_items": items, "grand_total": grand_total})

def delete_item(request, id):
    try: Cart.objects.get(id=id).delete()
    except: pass
    return redirect('cartlist')

# --- Payments ---
@csrf_exempt
def initiate_payment_all(request):
    if 'email' not in request.session:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    try:
        user = Register.objects.get(email=request.session['email'])
        items = Cart.objects.filter(user=user)
        
        if not items.exists():
            return JsonResponse({'error': 'Your cart is empty'})

        # Razorpay expects the amount in paise (multiply by 100)
        total = int(sum(item.total_cost for item in items) * 100) 
        
        # Safely fetch keys (Replace the fallbacks with your actual test keys if needed)
        key_id = getattr(settings, 'RAZOR_KEY_ID', 'rzp_test_YOUR_KEY_HERE')
        key_secret = getattr(settings, 'RAZOR_KEY_SECRET', 'YOUR_SECRET_HERE')

        client = razorpay.Client(auth=(key_id, key_secret))
        
        # Create the order in Razorpay
        order = client.order.create({
            "amount": total, 
            "currency": "INR", 
            "payment_capture": 1
        })
        
        return JsonResponse({
            "success": True,
            "order_id": order['id'], 
            "amount": total, 
            "key": key_id,  # Send key to frontend
            "user": {"name": user.name, "email": user.email, "phone": user.phone}
        })

    except Exception as e:
        print(f"❌ Razorpay Error: {e}")
        return JsonResponse({'error': str(e)}, status=500)

def confirm_payment_all(request, order_id, payment_id):
    user = Register.objects.get(email=request.session['email'])
    items = Cart.objects.filter(user=user)
    
    total_amount = sum(item.total_cost for item in items)
    
    # Create the final Order
    order = Order.objects.create(
        user=user, 
        order_id=order_id, 
        total_amount=total_amount, 
        status="Pending",
        payment_status=True
    )

    # Move items from Cart to OrderItem
    for c in items:
        OrderItem.objects.create(
            order=order,
            product=c.product,
            quantity=c.quantity,
            price=c.product.price
        )
        # Reduce Stock
        c.product.stock -= c.quantity
        c.product.save()

    # Clear the cart
    items.delete()
    
    ordered_items = OrderItem.objects.filter(order=order)
    return render(request, "payment_success.html", {"order": order, "items": ordered_items})

# ==========================================
# 5. RENTAL & OTHER FEATURES
# ==========================================
def bike_list(request):
    return render(request, "bike_list.html", {"bikes": Machine.objects.all()})

def weather(request):
    # Your OpenWeatherMap API Key
    api_key = "efad597011d94da7c04ea8ece5ae2bb2"
    context = {}

    if request.method == 'POST':
        try:
            # Check if we received GPS coordinates or a City name
            lat = request.POST.get('lat')
            lon = request.POST.get('lon')
            city = request.POST.get('place')

            if lat and lon:
                # API call using GPS Coordinates
                url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric"
            elif city:
                # API call using City Name
                url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
            else:
                return render(request, 'weather.html', {'error': 'Please enter a location.'})

            response = requests.get(url)
            d = response.json()

            # If the API successfully finds the location
            if response.status_code == 200:
                context = {
                    'place': d['name'],
                    'country': d['sys']['country'],
                    'temperature': round(d['main']['temp']),
                    'feels_like': round(d['main']['feels_like']),
                    'humidity': d['main']['humidity'],
                    'wind_speed': d['wind']['speed'],
                    'desc': d['weather'][0]['description'].title(),
                    'icon': d['weather'][0]['icon'], # Fetches the official weather icon code
                }
            else:
                context['error'] = "Location not found. Please try adjusting your search."

        except Exception as e:
            context['error'] = "An error occurred fetching the weather."

    return render(request, 'weather.html', context)

def crop_recommendation(request): return render(request, "crop_recommendation.html")
@csrf_exempt
def chatbot(request): return JsonResponse({})

# ==========================================
# 6. ADMIN DASHBOARD
# ==========================================
def admindash(request):
    total_sales = Order.objects.aggregate(t=Sum('total_amount'))['t']
    
    return render(request, 'admindash.html', {
        'total_users': Register.objects.count(), 
        'total_sales': total_sales if total_sales else 0, 
        'pending': Cart.objects.count() 
    })

def adlog(request):
    if request.method == 'POST' and request.POST.get('email') == 'admin@gmail.com' and request.POST.get('password') == '1234':
        request.session['email'] = 'admin@gmail.com'
        return redirect('admindash')
    return render(request, 'adlog.html')

def userlist(request): return render(request, 'userlist.html', {'user': Register.objects.all()})

def userdelete(request, uid):
    try: Register.objects.get(id=uid).delete()
    except: pass
    return redirect('userlist')

def feedlist(request): return render(request, 'feedlist.html', {'f': Feedback.objects.all()})

def sales_report(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="sales_report.pdf"'
    doc = SimpleDocTemplate(response, pagesize=letter)
    
    data = [["Order ID", "User", "Total Amount", "Status"]]
    for t in Order.objects.all(): 
        data.append([t.order_id, t.user.name, str(t.total_amount), t.status])
    
    doc.build([Table(data)])
    return response

def admin_delivery_agent_list(request): 
    return render(request, 'admindeliveryagentlist.html', {"agents": DeliveryAgent.objects.all()})

def add_delivery_agent(request):
    if request.method == "POST": 
        DeliveryAgent.objects.create(
            name=request.POST.get("name"), 
            phone=request.POST.get("phone"), 
            is_available=request.POST.get("is_available") == "on"
        )
        return redirect("admin_delivery_agent_list")
    return render(request, "add_delivery_agent.html")

def delete_delivery_agent(request, id): 
    try: DeliveryAgent.objects.get(id=id).delete()
    except: pass
    return redirect('admin_delivery_agent_list')