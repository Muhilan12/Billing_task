from django.urls import path
from . import views

urlpatterns = [
    path('', views.billing_page, name='billing_page'),
    path('history/', views.history_page, name='purchase_history'),
    path('purchase/<int:pk>/', views.purchase_detail, name='purchase_detail'),
]
