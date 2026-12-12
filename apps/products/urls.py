from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.HomePageView.as_view(), name='home'),
    path('products/', views.ProductListView.as_view(), name='product_list'),
    path('products/add/', views.ProductCreateView.as_view(), name='product_add'),
    path('products/analytics/', views.AnalyticsView.as_view(), name='analytics'),
    path('products/category/<slug:category_slug>/', views.ProductListView.as_view(), name='product_list_by_category'),
    path('products/<slug:product_slug>/', views.ProductDetailView.as_view(), name='product_detail'),
    path('products/<slug:product_slug>/edit/', views.ProductUpdateView.as_view(), name='product_edit'),
    path('products/<slug:product_slug>/remove/', views.ProductDeleteView.as_view(), name='product_remove'),
    path('products/<int:product_id>/favorite/', views.ToggleFavoriteView.as_view(), name='toggle_favorite'),
    path('compatibility/', views.CompatibilityView.as_view(), name='compatibility'),
    path('compatibility/', views.CompatibilityView.as_view(), name='compatibility'),
    path('feedback/', views.FeedbackCreateView.as_view(), name='feedback'),

]
