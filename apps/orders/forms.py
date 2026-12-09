from django import forms
from .models import Order


class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['full_name', 'phone', 'email', 'city', 'address', 'payment_method', 'comment']
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Иванов Иван Иванович'}),
            'phone': forms.TextInput(attrs={'placeholder': '+7 (900) 000-00-00'}),
            'email': forms.EmailInput(attrs={'placeholder': 'example@mail.ru'}),
            'city': forms.TextInput(attrs={'placeholder': 'Челябинск'}),
            'address': forms.TextInput(attrs={'placeholder': 'ул. Ленина, д. 50, кв. 12'}),
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Код домофона, удобное время доставки...'}),
        }
