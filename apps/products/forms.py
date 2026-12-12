from django import forms
from .models import Product, Feedback

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['title', 'category', 'manufacturer', 'price', 'stock', 'image', 'description']

        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': "Например: Витамин С 1000мг (60 капсул)"
            }),
            'price': forms.NumberInput(attrs={
                'placeholder': "0.00",
                'step': "0.01"
            }),
            'stock': forms.NumberInput(attrs={
                'placeholder': "10",
                'min': "0"
            }),
            'image': forms.ClearableFileInput(attrs={
                'accept': 'image/*'
            }),
            'description': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': "Укажите дозировку, состав добавки и правила приема..."
            })
        }

        labels = {
            'title': 'Название товара',
            'category': 'Категория',
            'manufacturer': 'Производитель',
            'price': 'Цена (руб)',
            'stock': 'Остаток на складе (шт.)',
            'image': 'Фотография товара',
            'description': 'Описание и состав'
        }

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        if len(title) < 3:
            raise forms.ValidationError('Название должно содержать не менее 3 символов.')
        return title

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price <= 0:
            raise forms.ValidationError('Цена должна быть больше нуля.')
        return price


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['name', 'contact', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Как к вам обращаться?'}),
            'contact': forms.TextInput(attrs={'placeholder': 'example@mail.ru или +7 (900) 000-00-00'}),
            'message': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Опишите ваш вопрос или предложение...'}),
        }
