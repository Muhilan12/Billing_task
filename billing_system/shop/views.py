import math
import threading
from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.contrib import messages

from .models import Product, Customer, Purchase, PurchaseItem, Denomination
from .forms import BillingForm


def send_invoice(customer_email, purchase, items):

    def _send():
        lines = []
        lines.append("=======================================")
        lines.append(f"🧾 INVOICE - Purchase #{purchase.id}")
        lines.append("=======================================")
        lines.append(f"Customer Email : {purchase.customer.email}")
        lines.append(f"Date           : {purchase.created_at.strftime('%d-%b-%Y %I:%M %p')}")
        lines.append("")
        lines.append("Items Purchased:")
        lines.append("---------------------------------------")

        
        for it in items:
            lines.append(f"{it.product.name:<20} | Qty: {it.quantity:<3} | ₹{it.unit_price:>7.2f} x {it.quantity:<3} = ₹{it.total_price:>8.2f}")

        lines.append("---------------------------------------")
        lines.append(f"Subtotal (no tax):   ₹{purchase.total_price_without_tax:>8.2f}")
        lines.append(f"Tax:                 ₹{purchase.total_tax:>8.2f}")
        lines.append(f"Net Total:           ₹{purchase.net_price:>8.2f}")
        lines.append(f"Rounded Net Price:   ₹{purchase.rounded_net_price:>8.2f}")
        lines.append(f"Amount Paid:         ₹{purchase.paid_amount:>8.2f}")
        lines.append(f"Balance / Change:    ₹{purchase.balance_amount:>8.2f}")
        lines.append("=======================================")
        lines.append("Thank you for shopping with us!")
        lines.append("=======================================")

        message_body = "\n".join(lines)

        send_mail(
            subject=f"Invoice for Purchase #{purchase.id}",
            message=message_body,
            from_email="yourshop@gmail.com",  
            recipient_list=[customer_email],
            fail_silently=False,
        )

    thread = threading.Thread(target=_send)
    thread.daemon = True
    thread.start()


def compute_change(change_value, denom_list):
    remaining = int(change_value)
    result = {}
    denoms_sorted = sorted(denom_list, key=lambda d: -d.value)

    for d in denoms_sorted:
        if remaining <= 0:
            break
        max_notes = remaining // d.value
        use = min(max_notes, d.count_available)
        if use > 0:
            result[d.value] = use
            remaining -= d.value * use
    return result, remaining


def billing_page(request):
    if request.method == 'POST':
        form = BillingForm(request.POST)
        product_ids = request.POST.getlist('product_id[]')
        quantities = request.POST.getlist('quantity[]')

        denom_inputs = {}
        for denom in Denomination.objects.all():
            val = request.POST.get(f"denom_{denom.value}", "0")
            try:
                denom_inputs[denom.value] = int(val)
            except ValueError:
                denom_inputs[denom.value] = 0

        for value, cnt in denom_inputs.items():
            d_obj, _ = Denomination.objects.get_or_create(value=value)
            d_obj.count_available = cnt
            d_obj.save()

        items = []
        for pid, qty in zip(product_ids, quantities):
            pid = pid.strip()
            if not pid:
                continue
            try:
                qty_int = int(qty)
            except ValueError:
                continue
            if qty_int <= 0:
                continue
            try:
                product = Product.objects.get(product_id=pid)
            except Product.DoesNotExist:
                messages.error(request, f"Product ID {pid} not found.")
                return redirect('billing_page')

            items.append({
                'product': product,
                'quantity': qty_int,
                'unit_price': float(product.unit_price),
                'tax_percentage': float(product.tax_percentage)
            })

        if not items:
            messages.error(request, "No valid products added.")
            return redirect('billing_page')

        if not form.is_valid():
            messages.error(request, "Invalid form.")
            return redirect('billing_page')

        customer_email = form.cleaned_data['customer_email']
        paid_amount = float(form.cleaned_data['paid_amount'])

        total_without_tax, total_tax = 0.0, 0.0
        for it in items:
            subtotal = it['unit_price'] * it['quantity']
            tax_amt = subtotal * (it['tax_percentage'] / 100.0)
            total_without_tax += subtotal
            total_tax += tax_amt

        net_price = total_without_tax + total_tax
        rounded_net_price = math.floor(net_price)
        balance = paid_amount - rounded_net_price
        balance_to_return = int(balance) if balance > 0 else 0

        denoms = list(Denomination.objects.all())
        change_breakup, leftover = compute_change(balance_to_return, denoms)

        cust, _ = Customer.objects.get_or_create(email=customer_email)
        purchase = Purchase.objects.create(
            customer=cust,
            total_price_without_tax=round(total_without_tax, 2),
            total_tax=round(total_tax, 2),
            net_price=round(net_price, 2),
            rounded_net_price=rounded_net_price,
            paid_amount=round(paid_amount, 2),
            balance_amount=round(balance, 2)
        )

        for it in items:
            subtotal = it['unit_price'] * it['quantity']
            tax_amt = subtotal * (it['tax_percentage'] / 100.0)
            total_price = subtotal + tax_amt
            PurchaseItem.objects.create(
                purchase=purchase,
                product=it['product'],
                quantity=it['quantity'],
                unit_price=it['unit_price'],
                tax_percentage=it['tax_percentage'],
                subtotal_without_tax=subtotal,
                tax_amount=tax_amt,
                total_price=total_price
            )
            it['product'].stock = max(0, it['product'].stock - it['quantity'])
            it['product'].save()

        for val, used_count in change_breakup.items():
            d = Denomination.objects.get(value=val)
            d.count_available = max(0, d.count_available - used_count)
            d.save()

        send_invoice(customer_email, purchase, purchase.items.all())

        return render(request, 'page2.html', {
            'purchase': purchase,
            'items': purchase.items.all(),
            'change_breakup': change_breakup,
            'leftover_change': leftover,
        })

    form = BillingForm()
    denoms = Denomination.objects.all().order_by('-value')
    return render(request, 'page1.html', {'form': form, 'denominations': denoms})


def history_page(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        if not email:
            messages.error(request, "Enter an email.")
            return redirect('purchase_history')
        try:
            cust = Customer.objects.get(email=email)
        except Customer.DoesNotExist:
            messages.error(request, "Customer not found.")
            return redirect('purchase_history')
        purchases = Purchase.objects.filter(customer=cust).order_by('-created_at')
        return render(request, 'history.html', {'customer': cust, 'purchases': purchases})
    return render(request, 'history.html')


def purchase_detail(request, pk):
    p = get_object_or_404(Purchase, pk=pk)
    return render(request, 'page2.html', {
        'purchase': p,
        'items': p.items.all(),
        'change_breakup': {},
        'leftover_change': 0
    })
