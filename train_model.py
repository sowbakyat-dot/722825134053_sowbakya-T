"""
ML Training Script — Run this ONCE before starting Django.
Generates synthetic dataset, trains models, saves best model + encoders.
Usage: python ml/train_model.py
"""

import os
import pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# ── 1. Generate synthetic dataset ──────────────────────────────────────────────
np.random.seed(42)
N = 2000

BRANDS  = ['BMW', 'Mercedes', 'Audi', 'Toyota', 'Honda', 'Ford', 'Hyundai', 'Kia',
           'Bentley', 'Lamborghini', 'Ferrari', 'Bugatti', 'Porsche', 'Aston Martin',
           'Land Rover']
MODELS  = ['Sedan', 'SUV', 'Coupe', 'Hatchback', 'Convertible']
FUELS   = ['Petrol', 'Diesel', 'Electric', 'Hybrid']
TRANS   = ['Manual', 'Automatic']

brand        = np.random.choice(BRANDS, N)
model        = np.random.choice(MODELS, N)
year         = np.random.randint(2005, 2024, N)
mileage      = np.random.randint(5000, 200000, N)
fuel_type    = np.random.choice(FUELS, N)
transmission = np.random.choice(TRANS, N)

# Price logic: newer + low mileage + premium brand = higher price
brand_premium = {'BMW': 1.4, 'Mercedes': 1.5, 'Audi': 1.3,
                 'Toyota': 1.0, 'Honda': 0.95, 'Ford': 0.9,
                 'Hyundai': 0.85, 'Kia': 0.85,
                 'Bentley': 4.5, 'Lamborghini': 5.5, 'Ferrari': 6.0, 'Bugatti': 8.0,
                 'Porsche': 3.5, 'Aston Martin': 4.0, 'Land Rover': 2.2}
fuel_premium  = {'Electric': 1.2, 'Hybrid': 1.1, 'Diesel': 1.0, 'Petrol': 0.95}

base_price = 15000
prices = []
for i in range(N):
    p = (base_price
         * brand_premium[brand[i]]
         * fuel_premium[fuel_type[i]]
         * (1 + (year[i] - 2005) * 0.04)
         * (1 - mileage[i] / 300000)
         + np.random.normal(0, 1500))
    prices.append(max(p, 2000))

df = pd.DataFrame({
    'Brand': brand, 'Model': model, 'Year': year,
    'Mileage': mileage, 'FuelType': fuel_type,
    'Transmission': transmission, 'SellingPrice': prices
})

os.makedirs('ml/models', exist_ok=True)
df.to_csv('ml/car_data.csv', index=False)
print(f"Dataset created: {df.shape[0]} rows")

# ── 2. EDA plots ───────────────────────────────────────────────────────────────
os.makedirs('static/images', exist_ok=True)

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
sns.boxplot(data=df, x='Brand', y='SellingPrice', hue='Brand', ax=axes[0], palette='Set2', legend=False)
axes[0].set_title('Price by Brand')
axes[0].tick_params(axis='x', rotation=45)

sns.scatterplot(data=df, x='Mileage', y='SellingPrice',
                hue='FuelType', alpha=0.5, ax=axes[1], palette='Set1')
axes[1].set_title('Mileage vs Selling Price')
plt.tight_layout()
plt.savefig('static/images/eda_plots.png', dpi=100)
plt.close()

# ── 3. Preprocessing ───────────────────────────────────────────────────────────
encoders = {}
for col in ['Brand', 'Model', 'FuelType', 'Transmission']:
    le = LabelEncoder()
    df[col] = le.fit_transform(df[col])
    encoders[col] = le

X = df.drop('SellingPrice', axis=1)
y = df['SellingPrice']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# ── 4. Train & evaluate models ─────────────────────────────────────────────────
models = {
    'LinearRegression': LinearRegression(),
    'RandomForest':     RandomForestRegressor(n_estimators=100, random_state=42)
}

results = {}
for name, m in models.items():
    m.fit(X_train, y_train)
    preds = m.predict(X_test)
    results[name] = {
        'model': m,
        'MAE':   mean_absolute_error(y_test, preds),
        'RMSE':  np.sqrt(mean_squared_error(y_test, preds)),
        'R2':    r2_score(y_test, preds)
    }
    print(f"{name} -> MAE: {results[name]['MAE']:.0f} | "
          f"RMSE: {results[name]['RMSE']:.0f} | R2: {results[name]['R2']:.4f}")

# ── 5. Select best model (highest R2) ─────────────────────────────────────────
best_name = max(results, key=lambda k: results[k]['R2'])
best_model = results[best_name]['model']
print(f"\nBest model: {best_name}")

# ── 6. Feature importance plot ─────────────────────────────────────────────────
if hasattr(best_model, 'feature_importances_'):
    fi = pd.Series(best_model.feature_importances_, index=X.columns).sort_values()
    fig, ax = plt.subplots(figsize=(8, 5))
    fi.plot(kind='barh', ax=ax, color='steelblue')
    ax.set_title('Feature Importance')
    plt.tight_layout()
    plt.savefig('static/images/feature_importance.png', dpi=100)
    plt.close()

# ── 7. Save model + encoders ───────────────────────────────────────────────────
with open('ml/models/best_model.pkl', 'wb') as f:
    pickle.dump(best_model, f)
with open('ml/models/encoders.pkl', 'wb') as f:
    pickle.dump(encoders, f)

# Save column order for prediction
feature_cols = list(X.columns)
with open('ml/models/feature_cols.pkl', 'wb') as f:
    pickle.dump(feature_cols, f)

# Save label options for form dropdowns
label_options = {col: list(enc.classes_) for col, enc in encoders.items()}
with open('ml/models/label_options.pkl', 'wb') as f:
    pickle.dump(label_options, f)

# Save price stats for investment threshold
with open('ml/models/price_stats.pkl', 'wb') as f:
    pickle.dump({'median': float(y.median()), 'mean': float(y.mean())}, f)

print("All model files saved to ml/models/")
print("EDA plots saved to static/images/")
