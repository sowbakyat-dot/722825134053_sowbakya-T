from django import forms
from .models import UserProfile


class RegisterForm(forms.Form):
    full_name  = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}))
    email      = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'}))
    phone      = forms.CharField(max_length=20, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}))
    username   = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a Username'}))
    password   = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm Password'}))

    def clean_username(self):
        username = self.cleaned_data['username']
        if UserProfile.objects.filter(username=username).exists():
            raise forms.ValidationError('Username already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email']
        if UserProfile.objects.filter(email=email).exists():
            raise forms.ValidationError('Email already registered.')
        return email

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('password') != cleaned.get('confirm_password'):
            self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned


class LoginForm(forms.Form):
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'}))


class CarPredictionForm(forms.Form):
    # Choices are populated dynamically in the view from saved label_options.pkl
    brand        = forms.ChoiceField(label='Brand')
    model        = forms.ChoiceField(label='Model')
    year         = forms.IntegerField(label='Year', min_value=2000, max_value=2024)
    mileage      = forms.IntegerField(label='Mileage (km)', min_value=0, max_value=500000)
    fuel_type    = forms.ChoiceField(label='Fuel Type')
    transmission = forms.ChoiceField(label='Transmission')

    def __init__(self, *args, label_options=None, **kwargs):
        super().__init__(*args, **kwargs)
        if label_options:
            self.fields['brand'].choices        = [(v, v) for v in label_options['Brand']]
            self.fields['model'].choices        = [(v, v) for v in label_options['Model']]
            self.fields['fuel_type'].choices    = [(v, v) for v in label_options['FuelType']]
            self.fields['transmission'].choices = [(v, v) for v in label_options['Transmission']]
