from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from apps.products.models import Category, Product


class ShopSmokeTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='buyer', password='password123')
        self.admin = User.objects.create_superuser(username='admin', email='a@b.ru', password='password123')

        self.category = Category.objects.create(name='Витамины', slug='vitamins')
        self.product = Product.objects.create(
            seller=self.admin,
            category=self.category,
            title='Витамин D3 5000 МЕ',
            description='Дозировка 5000 МЕ',
            price=Decimal('1200.00'),
            stock=5,
            status='published'
        )

    def test_public_pages_and_slugs(self):
        """Проверка открытия главной, каталога, ЧПУ-слага товара, поиска и конфигуратора."""
        self.assertEqual(self.client.get(reverse('products:home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('products:product_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('products:compatibility')).status_code, 200)

        # Проверяем автогенерацию слага и открытие карточки товара
        self.assertEqual(self.product.slug, 'vitamin-d3-5000-me')
        detail_url = reverse('products:product_detail', kwargs={'product_slug': self.product.slug})
        self.assertEqual(self.client.get(detail_url).status_code, 200)

        # Проверяем, что счетчик переходов увеличился
        self.product.refresh_from_db()
        self.assertEqual(self.product.views_count, 1)

        # Проверяем поиск по каталогу
        search_resp = self.client.get(reverse('products:product_list'), {'q': 'витамин'})
        self.assertContains(search_resp, 'Витамин D3 5000 МЕ')

    def test_permissions_for_admin_pages(self):
        """Обычный пользователь не должен попадать в добавление товара и аналитику."""
        self.client.login(username='buyer', password='password123')
        self.assertEqual(self.client.get(reverse('products:product_add')).status_code, 403)
        self.assertEqual(self.client.get(reverse('products:analytics')).status_code, 403)

        # Администратору доступ открыт
        self.client.login(username='admin', password='password123')
        self.assertEqual(self.client.get(reverse('products:product_add')).status_code, 200)
        self.assertEqual(self.client.get(reverse('products:analytics')).status_code, 200)

    def test_ajax_cart_stock_and_order_flow(self):
        """Проверка AJAX-корзины, резервирования остатков и оформления заказа."""
        self.client.login(username='buyer', password='password123')

        # Добавляем товар через AJAX
        add_url = reverse('cart:cart_add', kwargs={'product_id': self.product.id})
        resp = self.client.post(add_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['total_items'], 1)

        # Проверяем, что остаток уменьшился с 5 до 4
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 4)

        # Оформляем заказ
        order_resp = self.client.post(reverse('orders:order_create'), {
            'full_name': 'Иванов Иван',
            'phone': '+79001112233',
            'email': 'ivan@test.ru',
            'city': 'Челябинск',
            'address': 'ул. Ленина, 1',
            'payment_method': 'card_online',
            'comment': 'Тестовый заказ'
        })
        self.assertEqual(order_resp.status_code, 302)
        self.assertEqual(self.user.orders.count(), 1)
