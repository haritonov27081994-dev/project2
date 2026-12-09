from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from apps.products.models import Product


class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('processing', 'В сборке'),
        ('shipped', 'Передан в доставку'),
        ('delivered', 'Доставлен'),
        ('canceled', 'Отменен'),
    ]

    PAYMENT_CHOICES = [
        ('card_online', 'Картой онлайн'),
        ('card_courier', 'Картой при получении'),
        ('cash', 'Наличными при получении'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name='orders',
        verbose_name="Покупатель",
        null=True,
        blank=True
    )
    full_name = models.CharField(max_length=150, verbose_name="ФИО получателя")
    phone = models.CharField(max_length=30, verbose_name="Телефон")
    email = models.EmailField(blank=True, verbose_name="Email")
    city = models.CharField(max_length=100, default="Челябинск", verbose_name="Город")
    address = models.CharField(max_length=255, verbose_name="Адрес доставки (улица, дом, квартира)")
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default='card_online',
        verbose_name="Способ оплаты"
    )
    comment = models.TextField(blank=True, verbose_name="Комментарий к заказу")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='new',
        verbose_name="Статус заказа"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата оформления")

    class Meta:
        verbose_name = 'заказ'
        verbose_name_plural = 'заказы'
        ordering = ['-created_at']

    def get_total_cost(self):
        return sum((item.get_cost() for item in self.items.all()), Decimal('0.00'))

    def __str__(self):
        return f"Заказ №{self.id} от {self.full_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name="Заказ"
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        related_name='order_items',
        verbose_name="Товар",
        null=True
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена на момент покупки")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")

    class Meta:
        verbose_name = 'позиция заказа'
        verbose_name_plural = 'позиции заказа'

    def get_cost(self):
        return self.price * self.quantity

    def __str__(self):
        return f"{self.product.title if self.product else 'Удаленный товар'} x {self.quantity}"
