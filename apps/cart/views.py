from decimal import Decimal
from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import TemplateView
from django.contrib import messages
from apps.products.models import Product


class CartDetailView(TemplateView):
    template_name = 'cart/cart_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cart = self.request.session.get('cart', {})
        product_ids = [int(pid) for pid in cart.keys()]
        products = Product.objects.filter(id__in=product_ids)

        cart_items = []
        total_price = Decimal('0.00')

        for product in products:
            quantity = cart.get(str(product.id), 0)
            subtotal = product.price * quantity
            total_price += subtotal
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'subtotal': subtotal,
            })

        context['cart_items'] = cart_items
        context['total_price'] = total_price
        return context


class CartAddAjaxView(View):
    """Добавляет 1 шт. в корзину и сразу уменьшает остаток на складе."""
    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id, status='published')

        if product.stock <= 0:
            return JsonResponse({
                'status': 'error',
                'message': f'Товар «{product.title}» закончился на складе.'
            }, status=400)

        # Уменьшаем остаток на 1 шт.
        Product.objects.filter(id=product.id).update(stock=F('stock') - 1)
        product.refresh_from_db(fields=['stock'])

        cart = request.session.get('cart', {})
        pid_str = str(product.id)
        cart[pid_str] = cart.get(pid_str, 0) + 1
        request.session['cart'] = cart
        request.session.modified = True

        return JsonResponse({
            'status': 'ok',
            'product_id': product.id,
            'product_qty': cart[pid_str],
            'remaining_stock': product.stock,
            'total_items': sum(cart.values()),
            'message': f'Товар «{product.title}» добавлен в корзину! (Осталось: {product.stock} шт.)'
        })


class CartUpdateView(View):
    """Изменение количества в корзине с пересчетом остатков на складе."""
    def post(self, request, product_id, action):
        cart = request.session.get('cart', {})
        pid_str = str(product_id)

        if pid_str in cart:
            product = get_object_or_404(Product, id=product_id)

            if action == 'increase':
                if product.stock > 0:
                    Product.objects.filter(id=product.id).update(stock=F('stock') - 1)
                    cart[pid_str] += 1
                else:
                    messages.warning(request, f'Товар «{product.title}» больше не остался на складе.')
            elif action == 'decrease':
                Product.objects.filter(id=product.id).update(stock=F('stock') + 1)
                cart[pid_str] -= 1
                if cart[pid_str] <= 0:
                    del cart[pid_str]
            elif action == 'remove':
                qty = cart[pid_str]
                Product.objects.filter(id=product.id).update(stock=F('stock') + qty)
                del cart[pid_str]

            request.session['cart'] = cart
            request.session.modified = True

        return redirect('cart:cart_detail')


class CartClearView(View):
    """Очистка корзины с возвратом всех зарезервированных товаров на склад."""
    def post(self, request):
        cart = request.session.get('cart', {})
        for pid_str, qty in cart.items():
            Product.objects.filter(id=int(pid_str)).update(stock=F('stock') + qty)

        request.session['cart'] = {}
        request.session.modified = True
        messages.info(request, 'Корзина очищена, товары возвращены на склад.')
        return redirect('cart:cart_detail')
