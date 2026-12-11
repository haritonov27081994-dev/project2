from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from apps.products.models import Category, Product
from apps.products.forms import ProductForm
from apps.orders.models import Order


class ShopComprehensiveTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='buyer', password='password123')
        self.admin = User.objects.create_superuser(username='admin', email='a@b.ru', password='password123')

        self.cat_vitamins = Category.objects.create(name='Витамины', slug='vitamins')
        self.cat_minerals = Category.objects.create(name='Минералы', slug='minerals')

        self.product = Product.objects.create(
            seller=self.admin,
            category=self.cat_vitamins,
            title='Витамин D3 5000 МЕ',
            description='Дозировка 5000 МЕ',
            price=Decimal('1200.00'),
            stock=2,
            status='published'
        )

    def test_01_public_pages_and_slugs(self):
        """1. Проверка публичных страниц, ЧПУ-слагов, поиска и однократного счетчика переходов."""
        self.assertEqual(self.client.get(reverse('products:home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('products:product_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('products:compatibility')).status_code, 200)

        self.assertEqual(self.product.slug, 'vitamin-d3-5000-me')
        detail_url = reverse('products:product_detail', kwargs={'product_slug': self.product.slug})
        self.assertEqual(self.client.get(detail_url).status_code, 200)

        self.product.refresh_from_db()
        self.assertEqual(self.product.views_count, 1)

        search_resp = self.client.get(reverse('products:product_list'), {'q': 'витамин'})
        self.assertContains(search_resp, 'Витамин D3 5000 МЕ')

    def test_02_permissions_and_draft_visibility(self):
        """2. Проверка прав доступа и скрытия неопубликованных товаров от покупателей."""
        draft = Product.objects.create(
            seller=self.admin,
            category=self.cat_vitamins,
            title='Скрытый БАД',
            description='На проверке',
            price=Decimal('900.00'),
            stock=5,
            status='pending'
        )
        draft_url = reverse('products:product_detail', kwargs={'product_slug': draft.slug})

        self.client.login(username='buyer', password='password123')
        self.assertEqual(self.client.get(reverse('products:product_add')).status_code, 403)
        self.assertEqual(self.client.get(reverse('products:analytics')).status_code, 403)
        self.assertEqual(self.client.get(draft_url).status_code, 403)

        self.client.login(username='admin', password='password123')
        self.assertEqual(self.client.get(reverse('products:product_add')).status_code, 200)
        self.assertEqual(self.client.get(reverse('products:analytics')).status_code, 200)
        self.assertEqual(self.client.get(draft_url).status_code, 200)

    def test_03_stock_limits_and_cart_restore(self):
        """3. Защита от превышения остатка на складе и возврат товара при очистке корзины."""
        add_url = reverse('cart:cart_add', kwargs={'product_id': self.product.id})

        self.assertEqual(self.client.post(add_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest').status_code, 200)
        self.assertEqual(self.client.post(add_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest').status_code, 200)

        resp_over = self.client.post(add_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp_over.status_code, 400)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)

        self.client.post(reverse('cart:cart_clear'))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)

    def test_04_order_creation_and_empty_cart_protection(self):
        """4. Оформление заказа и защита от оформления при пустой корзине."""
        self.client.login(username='buyer', password='password123')

        self.client.post(reverse('orders:order_create'), {
            'full_name': 'Иванов Иван',
            'phone': '+79001112233',
            'city': 'Челябинск',
            'address': 'ул. Ленина, 1',
            'payment_method': 'card_online',
        })
        self.assertEqual(Order.objects.count(), 0)

        add_url = reverse('cart:cart_add', kwargs={'product_id': self.product.id})
        self.client.post(add_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')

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
        self.assertEqual(self.user.orders.first().get_total_cost(), Decimal('1200.00'))

    def test_05_favorites_and_category_filtering(self):
        """5. Добавление/удаление из избранного и фильтрация по категориям."""
        mineral = Product.objects.create(
            seller=self.admin,
            category=self.cat_minerals,
            title='Магний Хелат',
            description='400 мг',
            price=Decimal('1500.00'),
            stock=10,
            status='published'
        )

        cat_url = reverse('products:product_list_by_category', kwargs={'category_slug': 'vitamins'})
        resp = self.client.get(cat_url)
        self.assertContains(resp, 'Витамин D3 5000 МЕ')
        self.assertNotContains(resp, 'Магний Хелат')

        self.client.login(username='buyer', password='password123')
        fav_url = reverse('products:toggle_favorite', kwargs={'product_id': mineral.id})
        self.client.post(fav_url)
        self.assertIn(mineral, self.user.favorite_products.all())

        self.client.post(fav_url)
        self.assertNotIn(mineral, self.user.favorite_products.all())

    def test_06_form_validation_and_unique_slugs(self):
        """6. Валидация отрицательной цены в форме и генерация уникальных слагов при дублях."""
        invalid_form = ProductForm(data={
            'title': 'Тест',
            'price': '-100.00',
            'stock': '5',
            'description': 'Описание'
        })
        self.assertFalse(invalid_form.is_valid())
        self.assertIn('price', invalid_form.errors)

        duplicate = Product.objects.create(
            seller=self.admin,
            category=self.cat_vitamins,
            title='Витамин D3 5000 МЕ',
            description='Другая партия',
            price=Decimal('1300.00'),
            stock=3,
            status='published'
        )
        self.assertEqual(duplicate.slug, 'vitamin-d3-5000-me-1')

    def test_07_user_registration_and_profile_access(self):
        """7. Регистрация нового пользователя, вход и защита профиля от гостей."""
        profile_url = reverse('users:profile')
        # Гостя должно перенаправить на страницу входа (302)
        self.assertEqual(self.client.get(profile_url).status_code, 302)

        # Регистрируем нового пользователя
        reg_resp = self.client.post(reverse('users:register'), {
            'username': 'new_client',
            'email': 'client@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertEqual(reg_resp.status_code, 302)
        self.assertTrue(User.objects.filter(username='new_client').exists())

        # После регистрации профиль доступен (200)
        self.assertEqual(self.client.get(profile_url).status_code, 200)

    def test_08_ajax_cart_update_buttons(self):
        """8. Проверка AJAX-обновления количества (+, -, удалить) внутри корзины."""
        add_url = reverse('cart:cart_add', kwargs={'product_id': self.product.id})
        self.client.post(add_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')  # stock: 2 -> 1

        # Нажимаем "+" в корзине
        inc_url = reverse('cart:cart_update', kwargs={'product_id': self.product.id, 'action': 'increase'})
        resp_inc = self.client.post(inc_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp_inc.status_code, 200)
        self.assertEqual(resp_inc.json()['item_qty'], 2)
        self.assertEqual(resp_inc.json()['item_subtotal'], '2400.00')

        # Нажимаем "-" в корзине
        dec_url = reverse('cart:cart_update', kwargs={'product_id': self.product.id, 'action': 'decrease'})
        resp_dec = self.client.post(dec_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resp_dec.json()['item_qty'], 1)

        # Нажимаем "удалить"
        rem_url = reverse('cart:cart_update', kwargs={'product_id': self.product.id, 'action': 'remove'})
        resp_rem = self.client.post(rem_url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertTrue(resp_rem.json()['removed'])
        self.assertEqual(resp_rem.json()['total_items'], 0)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)

    def test_09_admin_product_edit_and_delete(self):
        """9. Редактирование и удаление товара администратором через сайт."""
        self.client.login(username='admin', password='password123')

        edit_url = reverse('products:product_edit', kwargs={'product_slug': self.product.slug})
        resp_edit = self.client.post(edit_url, {
            'title': 'Витамин D3 5000 МЕ',
            'category': self.cat_vitamins.id,
            'price': '1450.00',
            'stock': '15',
            'description': 'Обновленная дозировка'
        })
        self.assertEqual(resp_edit.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, Decimal('1450.00'))
        self.assertEqual(self.product.stock, 15)

        del_url = reverse('products:product_remove', kwargs={'product_slug': self.product.slug})
        resp_del = self.client.post(del_url)
        self.assertEqual(resp_del.status_code, 302)
        self.assertFalse(Product.objects.filter(id=self.product.id).exists())

    def test_10_synergy_recommendations_logic(self):
        """10. Проверка умного подбора синергистов (D3 -> K2 и Магний) в карточке товара."""
        k2 = Product.objects.create(
            seller=self.admin,
            category=self.cat_vitamins,
            title='Витамин K2 MK-7',
            description='100 мкг',
            price=Decimal('980.00'),
            stock=5,
            status='published'
        )
        detail_url = reverse('products:product_detail', kwargs={'product_slug': self.product.slug})
        resp = self.client.get(detail_url)
        self.assertIn(k2, resp.context['recommended_products'])
