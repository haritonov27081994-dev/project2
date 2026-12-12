from django.contrib import admin
from .models import Category, Manufacturer, Product, Feedback


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'website')
    list_filter = ('country',)
    search_fields = ('name', 'country')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'category', 'manufacturer', 'price', 'stock', 'status', 'created_at')
    list_filter = ('status', 'category', 'manufacturer', 'created_at')
    search_fields = ('title', 'description', 'manufacturer__name')
    list_editable = ('status', 'stock')
    prepopulated_fields = {'slug': ('title',)}
    fields = ('seller', 'category', 'manufacturer', 'title', 'slug', 'description', 'price', 'stock', 'image', 'status')


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact', 'subject', 'is_processed', 'created_at')
    list_filter = ('is_processed', 'subject', 'created_at')
    search_fields = ('name', 'contact', 'message')
    list_editable = ('is_processed',)
