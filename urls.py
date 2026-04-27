from django.urls import path
from . import views

urlpatterns = [
    path('',          views.home,          name='home'),
    path('predict/',  views.predict,       name='predict'),
    path('result/',   views.result,        name='result'),
    path('about/',    views.about,         name='about'),
    path('login/',    views.login_view,    name='login'),
    path('logout/',   views.logout_view,   name='logout'),
    path('register/', views.register_view, name='register'),
]
