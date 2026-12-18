from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from unidecode import unidecode


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Название категории")
    slug = models.SlugField(max_length=120, unique=True, verbose_name="URL-метка (slug)")

    class Meta:
        verbose_name = 'категория'
        verbose_name_plural = 'категории'
        ordering = ['name']

    def __str__(self):
        return self.name


class Manufacturer(models.Model):
    name = models.CharField(max_length=150, verbose_name="Название")
    country = models.CharField(max_length=100, verbose_name="Страна")
    website = models.URLField(blank=True, null=True, verbose_name="Сайт")
    description = models.TextField(blank=True, verbose_name="Описание")

    class Meta:
        verbose_name = 'производитель'
        verbose_name_plural = 'производители'
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    STATUS_CHOICES = [
        ('pending', 'На проверке'),
        ('published', 'Опубликовано'),
        ('rejected', 'Отклонено'),
    ]

    seller = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name="Продавец",
        null=True,
        blank=True
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        related_name='products',
        verbose_name="Категория",
        null=True,
        blank=True
    )
    manufacturer = models.ForeignKey(
        Manufacturer,
        on_delete=models.SET_NULL,
        related_name='products',
        verbose_name="Производитель",
        null=True,
        blank=True
    )
    viewed_by_users = models.ManyToManyField(
        User,
        related_name='viewed_products',
        blank=True,
        verbose_name="Просмотрено пользователями"
    )
    views_count = models.PositiveIntegerField(
        default=0,
        verbose_name="Всего переходов (открытий)"
    )
    favorited_by = models.ManyToManyField(
        User,
        related_name='favorite_products',
        blank=True,
        verbose_name="В избранном у пользователей"
    )
    title = models.CharField(max_length=200, verbose_name="Название товара")
    slug = models.SlugField(max_length=220, unique=True, blank=True, null=True, verbose_name="URL-метка (slug)")
    description = models.TextField(verbose_name="Описание товара")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    stock = models.PositiveIntegerField(default=10, verbose_name="Остаток на складе (шт.)")
    image = models.ImageField(
        upload_to='products/%Y/%m/%d/',
        verbose_name="Изображение товара",
        blank=True,
        null=True
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="Статус модерации"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = 'товар'
        verbose_name_plural = 'товары'

    @property
    def in_stock(self):
        return self.stock > 0

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(unidecode(self.title)) or 'product'
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"





class Feedback(models.Model):
    SUBJECT_CHOICES = [
        ('question', 'Вопрос по товару или дозировке'),
        ('order', 'Вопрос по заказу и доставке'),
        ('cooperation', 'Сотрудничество'),
        ('other', 'Другое'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feedbacks',
        verbose_name="Пользователь"
    )
    name = models.CharField(max_length=120, verbose_name="Ваше имя")
    contact = models.CharField(max_length=150, verbose_name="Email или телефон для связи")
    subject = models.CharField(
        max_length=20,
        choices=SUBJECT_CHOICES,
        default='question',
        verbose_name="Тема обращения"
    )
    message = models.TextField(verbose_name="Сообщение")
    is_processed = models.BooleanField(default=False, verbose_name="Обработано")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата отправки")

    class Meta:
        verbose_name = 'обращение'
        verbose_name_plural = 'обратная связь'
        ordering = ['-created_at']

    def __str__(self):
        return f"Обращение от {self.name} ({self.get_subject_display()})"
