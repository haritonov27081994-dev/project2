
from django.db.models import F, Sum, Count
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import TemplateView, ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from .models import Category, Product, Feedback
from .forms import ProductForm, FeedbackForm




class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Доступ разрешен только администраторам (is_staff=True)."""
    def test_func(self):
        return self.request.user.is_staff


class HomePageView(TemplateView):
    template_name = 'products/index.html'


class ProductListView(ListView):
    model = Product
    template_name = 'products/product_list.html'
    context_object_name = 'products'
    paginate_by = 6

    def get_queryset(self):
        queryset = Product.objects.filter(status='published').order_by('-created_at')
        category_slug = self.kwargs.get('category_slug')
        self.search_query = self.request.GET.get('q', '').strip()

        if category_slug:
            self.current_category = get_object_or_404(Category, slug=category_slug)
            queryset = queryset.filter(category=self.current_category)
        else:
            self.current_category = None

        if self.search_query:
            q_lower = self.search_query.lower()
            queryset = [
                p for p in queryset
                if q_lower in p.title.lower() or q_lower in p.description.lower()
            ]

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['current_category'] = getattr(self, 'current_category', None)
        context['search_query'] = getattr(self, 'search_query', '')
        return context



class ProductDetailView(UserPassesTestMixin, DetailView):
    model = Product
    template_name = 'products/product_detail.html'
    context_object_name = 'product'
    slug_url_kwarg = 'product_slug'

    def test_func(self):
        product = self.get_object()
        if product.status == 'published':
            return True
        user = self.request.user
        return user.is_authenticated and user.is_staff

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        # Увеличиваем счетчик переходов строго 1 раз за открытие страницы
        Product.objects.filter(pk=self.object.pk).update(views_count=F('views_count') + 1)
        if request.user.is_authenticated:
            self.object.viewed_by_users.add(request.user)
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.object
        title_lower = product.title.lower()

        synergy_rules = [
            ('d3', ['k2', 'магний', 'омега-3'], 'Витамин K2 направляет кальций в кости, магний активирует D3, а Омега-3 улучшает его усвоение.'),
            ('железо', ['витамин c', 'метилфолат', 'b12'], 'Витамин C повышает усвоение железа в 2–3 раза, а B9 и B12 участвуют в кроветворении.'),
            ('магний', ['витамины группы b', 'd3', 'мелатонин'], 'Витамины группы B (особенно B6) помогают магнию проникать внутрь клеток и усиливают антистресс-эффект.'),
            ('цинк', ['витамин c', 'витамин a', 'селен'], 'Вместе с витамином C и селеном цинк создает мощную антиоксидантную защиту для иммунитета.'),
            ('коллаген', ['витамин c', 'коэнзим'], 'Витамин C необходим для синтеза собственного коллагена в коже и суставах.'),
            ('омега', ['d3', 'коэнзим', 'лецитин'], 'Полезные жиры усиливают биодоступность жирорастворимых антиоксидантов и поддерживают сосуды.'),
            ('протеин', ['креатин', 'bcaa', 'l-карнитин'], 'Идеальная связка для роста мышц, силовых показателей и быстрого восстановления после тренировок.'),
            ('креатин', ['протеин', 'bcaa', 'магний'], 'Совместный прием белка и креатина ускоряет прирост сухой мышечной массы.'),
        ]

        all_published = Product.objects.filter(status='published').exclude(id=product.id)
        recommended_products = []
        synergy_reason = "Эти добавки отлично дополняют друг друга в ежедневном рационе и не конкурируют за усвоение."

        for keyword, target_words, reason in synergy_rules:
            if keyword in title_lower:
                matches = [
                    p for p in all_published
                    if any(word in p.title.lower() for word in target_words)
                ]
                if matches:
                    recommended_products = matches[:4]
                    synergy_reason = reason
                    break

        if not recommended_products:
            recommended_products = list(
                all_published.exclude(category=product.category).order_by('?')[:4]
            )

        context['recommended_products'] = recommended_products
        context['synergy_reason'] = synergy_reason
        return context





class ProductCreateView(StaffRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'products/product_form.html'
    success_url = reverse_lazy('products:product_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Добавить новый товар"
        context['h1'] = "Добавление БАДа в каталог"
        context['submit_button_text'] = "Опубликовать в каталоге"
        return context

    def form_valid(self, form):
        form.instance.seller = self.request.user
        form.instance.status = 'published'
        messages.success(self.request, "Товар успешно добавлен и опубликован в каталоге!")
        return super().form_valid(form)


class ProductUpdateView(StaffRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'products/product_form.html'
    slug_url_kwarg = 'product_slug'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = "Редактировать товар"
        context['h1'] = "Редактирование БАДа"
        context['submit_button_text'] = "Сохранить изменения"
        return context

    def form_valid(self, form):
        messages.success(self.request, "Изменения товара успешно сохранены!")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('products:product_detail', kwargs={'product_slug': self.object.slug})


class ProductDeleteView(StaffRequiredMixin, DeleteView):
    model = Product
    template_name = 'products/product_remove_confirm.html'
    context_object_name = 'product'
    slug_url_kwarg = 'product_slug'
    success_url = reverse_lazy('products:product_list')

    def form_valid(self, form):
        messages.success(self.request, f'Товар «{self.object.title}» удален.')
        return super().form_valid(form)



class ToggleFavoriteView(LoginRequiredMixin, View):
    """Добавление или удаление товара из избранного с выводом messages.success."""
    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)

        if request.user in product.favorited_by.all():
            product.favorited_by.remove(request.user)
            messages.info(request, f'Товар «{product.title}» удален из избранного.')
        else:
            product.favorited_by.add(request.user)
            messages.success(request, f'Товар «{product.title}» успешно добавлен в избранное!')

        next_url = request.META.get('HTTP_REFERER')
        if next_url:
            return redirect(next_url)
        return redirect('products:product_detail', product_slug=product.slug)


class CompatibilityView(TemplateView):
    template_name = 'products/compatibility.html'


class AnalyticsView(StaffRequiredMixin, TemplateView):
    """Минимальная аналитика просмотров и переходов для администраторов."""
    template_name = 'products/analytics.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        products = Product.objects.annotate(
            unique_users_count=Count('viewed_by_users', distinct=True),
            favorites_count=Count('favorited_by', distinct=True)
        ).order_by('-views_count', '-unique_users_count')

        total_clicks = products.aggregate(total=Sum('views_count'))['total'] or 0
        total_unique_views = sum(p.unique_users_count for p in products)

        # Статистика по категориям
        categories_stats = Category.objects.annotate(
            products_count=Count('products', distinct=True),
            category_clicks=Sum('products__views_count')
        ).order_by('-category_clicks')

        context['products'] = products
        context['total_products'] = products.count()
        context['total_clicks'] = total_clicks
        context['total_unique_views'] = total_unique_views
        context['categories_stats'] = categories_stats
        return context


class FeedbackCreateView(CreateView):
    model = Feedback
    form_class = FeedbackForm
    template_name = 'products/feedback.html'
    success_url = reverse_lazy('products:feedback')

    def get_initial(self):
        initial = super().get_initial()
        if self.request.user.is_authenticated:
            initial['name'] = self.request.user.username
            if self.request.user.email:
                initial['contact'] = self.request.user.email
        return initial

    def form_valid(self, form):
        if self.request.user.is_authenticated:
            form.instance.user = self.request.user
        messages.success(self.request, 'Спасибо! Ваше сообщение отправлено. Мы свяжемся с вами в ближайшее время.')
        return super().form_valid(form)