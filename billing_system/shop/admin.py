from django.contrib import admin
from .models import Product, Customer, Purchase, PurchaseItem, Denomination


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('product_id', 'name', 'unit_price', 'tax_percentage', 'stock')
    search_fields = ('product_id', 'name')


@admin.register(Denomination)
class DenominationAdmin(admin.ModelAdmin):
    list_display = ('value', 'count_available')


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('email',)


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    readonly_fields = ('product', 'quantity', 'unit_price', 'tax_percentage', 'subtotal_without_tax', 'tax_amount', 'total_price')
    extra = 0


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'rounded_net_price', 'paid_amount', 'balance_amount', 'created_at')
    inlines = [PurchaseItemInline]
