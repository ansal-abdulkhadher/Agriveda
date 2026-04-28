from django.urls import path
from . import views

urlpatterns = [
    # --- Authentication ---
    path('', views.index, name='index'),
    path('index1/', views.index1, name='index1'),
    path('home/', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('edit/', views.edit, name='edit'),

    # --- AI Features ---
    path('camera_live/', views.camera_live, name='camera_live'),
    path('crop_recommendation/', views.crop_recommendation, name='crop_recommendation'),
    path('chatbot/', views.chatbot, name='chatbot'),

    # --- Shop & Products ---
    path('add_essentials/', views.add_essentials, name='add_essentials'),
    path('addpesti/', views.addpesti, name='addpesti'),
    path('list/', views.llist, name='list'),
    path('plist/', views.pllist, name='plist'),
    path('myproducts/', views.my_products, name='myproducts'),
    path('edit_product/<int:id>/', views.edit_product, name='edit_product'),
    path('delete_product/<int:id>/', views.delete_product, name='delete_product'),

    # --- Cart System ---
    # Fixed: "addcart" -> "add_cart" and "pid" -> "id"
    path('add_cart/<int:id>/', views.add_cart, name='add_cart'),
    path('cartlist/', views.cartlist, name='cartlist'),
    path('delete_item/<int:id>/', views.delete_item, name='delete_item'),

    # --- Payments ---
    path('initiate_payment_all/', views.initiate_payment_all, name='initiate_payment_all'),
    path('confirm_payment_all/<str:order_id>/<str:payment_id>/', views.confirm_payment_all, name='confirm_payment_all'),

    # --- Other Features ---
    path('weather/', views.weather, name='weather'),
    path('bike_list/', views.bike_list, name='bike_list'),
    path('feedback/', views.feedback_view, name='feedback'),
    path('view_feedback/', views.view_feedback, name='view_feedback'),

    # --- Admin ---
    path('adlog/', views.adlog, name='adlog'),
    path('admindash/', views.admindash, name='admindash'),
    path('userlist/', views.userlist, name='userlist'),
    path('userdelete/<int:uid>/', views.userdelete, name='userdelete'),
    path('feedlist/', views.feedlist, name='feedlist'),
    path('sales_report/', views.sales_report, name='sales_report'),
    path('admin_delivery_agent_list/', views.admin_delivery_agent_list, name='admin_delivery_agent_list'),
    path('add_delivery_agent/', views.add_delivery_agent, name='add_delivery_agent'),
    path('delete_delivery_agent/<int:id>/', views.delete_delivery_agent, name='delete_delivery_agent'),
]