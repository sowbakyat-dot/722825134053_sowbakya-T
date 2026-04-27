import pickle
import numpy as np
from pathlib import Path
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from .forms import CarPredictionForm, LoginForm, RegisterForm
from .models import UserProfile


# ── Load ML artifacts once at module level ─────────────────────────────────────
BASE = Path(__file__).resolve().parent.parent / 'ml' / 'models'

def _load(filename):
    with open(BASE / filename, 'rb') as f:
        return pickle.load(f)

try:
    MODEL        = _load('best_model.pkl')
    ENCODERS     = _load('encoders.pkl')
    FEATURE_COLS = _load('feature_cols.pkl')
    LABEL_OPTIONS = _load('label_options.pkl')
    PRICE_STATS  = _load('price_stats.pkl')
    MODEL_READY  = True
except FileNotFoundError:
    MODEL_READY  = False


# ── Views ──────────────────────────────────────────────────────────────────────

def register_view(request):
    if request.session.get('logged_in'):
        return redirect('home')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        UserProfile.objects.create(
            full_name=d['full_name'],
            email=d['email'],
            phone=d['phone'],
            username=d['username'],
            password=make_password(d['password']),
        )
        messages.success(request, 'Account created! Please log in.')
        return redirect('login')
    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.session.get('logged_in'):
        return redirect('home')
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        username = form.cleaned_data['username']
        password = form.cleaned_data['password']
        try:
            user = UserProfile.objects.get(username=username)
            if check_password(password, user.password):
                request.session['logged_in'] = True
                request.session['username'] = user.username
                request.session['full_name'] = user.full_name
                messages.success(request, f'Welcome back, {user.full_name}!')
                return redirect('home')
        except UserProfile.DoesNotExist:
            pass
        messages.error(request, 'Invalid username or password.')
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    request.session.flush()
    messages.info(request, 'You have been logged out.')
    return redirect('login')


def home(request):
    return render(request, 'home.html')


def about(request):
    return render(request, 'about.html')


def predict(request):
    if not MODEL_READY:
        return render(request, 'error.html', {
            'message': 'Model not trained yet. Run: python ml/train_model.py'
        })

    form = CarPredictionForm(label_options=LABEL_OPTIONS)

    if request.method == 'POST':
        form = CarPredictionForm(request.POST, label_options=LABEL_OPTIONS)
        if form.is_valid():
            return redirect('result')  # handled via session-less POST→GET below

    return render(request, 'predict.html', {'form': form})


def result(request):
    if not MODEL_READY:
        return render(request, 'error.html', {
            'message': 'Model not trained yet. Run: python ml/train_model.py'
        })

    if request.method != 'POST':
        return redirect('predict')

    form = CarPredictionForm(request.POST, label_options=LABEL_OPTIONS)
    if not form.is_valid():
        return render(request, 'predict.html', {'form': form})

    data = form.cleaned_data

    # Encode categorical inputs using saved LabelEncoders
    try:
        encoded = {
            'Brand':        ENCODERS['Brand'].transform([data['brand']])[0],
            'Model':        ENCODERS['Model'].transform([data['model']])[0],
            'Year':         data['year'],
            'Mileage':      data['mileage'],
            'FuelType':     ENCODERS['FuelType'].transform([data['fuel_type']])[0],
            'Transmission': ENCODERS['Transmission'].transform([data['transmission']])[0],
        }
    except ValueError as e:
        return render(request, 'error.html', {'message': f'Encoding error: {e}'})

    # Build feature array in correct column order
    X = np.array([[encoded[col] for col in FEATURE_COLS]])
    predicted_price = float(MODEL.predict(X)[0])

    # Investment logic: compare against median resale price
    threshold = PRICE_STATS['median']
    if predicted_price >= threshold * 0.90:
        investment = 'Good Investment'
        inv_class  = 'success'
        inv_icon   = '✅'
        inv_detail = (f'Predicted resale value of ${predicted_price:,.0f} is at or above '
                      f'the market median (${threshold:,.0f}). This car holds its value well.')
    else:
        investment = 'Not a Good Investment'
        inv_class  = 'danger'
        inv_icon   = '❌'
        inv_detail = (f'Predicted resale value of ${predicted_price:,.0f} is below '
                      f'the market median (${threshold:,.0f}). Expect higher depreciation.')

    context = {
        'predicted_price': f'{predicted_price:,.0f}',
        'investment':      investment,
        'inv_class':       inv_class,
        'inv_icon':        inv_icon,
        'inv_detail':      inv_detail,
        'brand':           data['brand'],
        'model':           data['model'],
        'year':            data['year'],
        'mileage':         f"{data['mileage']:,}",
        'fuel_type':       data['fuel_type'],
        'transmission':    data['transmission'],
    }
    return render(request, 'result.html', context)
