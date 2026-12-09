from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.views.generic import DetailView
from django.contrib import messages
from apps.products.models import Product
from .models import Order, OrderItem
from .forms import OrderCreateForm


class OrderCreateView(View):
    template_name = 'orders/order_create.html'

    def _get_cart_summary(self, request):
        cart = request.session.get('cart', {})
        product_ids = [int(pid) for pid in cart.keys()]
        products = Product.objects.filter(id__in=product_ids)

        cart_items = []
        total_price = Decimal('0.00')

        for product in products:
            qty = cart.get(str(product.id), 0)
            subtotal = product.price * qty
            total_price += subtotal
            cart_items.append({
                'product': product,
                'quantity': qty,
                'subtotal': subtotal,
            })
        return cart, cart_items, total_price

    def get(self, request):
        cart, cart_items, total_price = self._get_cart_summary(request)
        if not cart_items:
            messages.warning(request, 'Ваша корзина пуста. Добавьте товары перед оформлением заказа.')
            return redirect('products:product_list')

        initial_data = {}
        if request.user.is_authenticated:
            full_name = f"{request.user.first_name} {request.user.last_name}".strip()
            initial_data = {
                'full_name': full_name or request.user.username,
                'email': request.user.email,
            }

        form = OrderCreateForm(initial=initial_data)
        return render(request, self.template_name, {
            'form': form,
            'cart_items': cart_items,
            'total_price': total_price,
        })

    def post(self, request):
        cart, cart_items, total_price = self._get_cart_summary(request)
        if not cart_items:
            return redirect('products:product_list')

        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            if request.user.is_authenticated:
                order.user = request.user
            order.save()

            # Переносим каждую позицию из корзины в OrderItem
            # (остатки на складе уже были уменьшены при добавлении в корзину)
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    price=item['product'].price,
                    quantity=item['quantity'],
                )

            # Очищаем сессию корзины
            request.session['cart'] = {}
            request.session.modified = True

            messages.success(request, f'Спасибо! Ваш заказ №{order.id} успешно оформлен.')
            return redirect('orders:order_created', order_id=order.id)

        return render(request, self.template_name, {
            'form': form,
            'cart_items': cart_items,
            'total_price': total_price,
        })


class OrderCreatedView(DetailView):
    model = Order
    template_name = 'orders/order_created.html'
    context_object_name = 'order'
    pk_url_kwarg = 'order_id'
