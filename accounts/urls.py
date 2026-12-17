from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_student, name='register'),
    path('register/coordinator/', views.register_coordinator, name='register_coordinator'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/change-password/', views.change_password, name='change_password'),
]
