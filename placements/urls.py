from django.urls import path
from . import views

app_name = 'placements'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('placements/', views.placement_list, name='placement_list'),
    path('placements/add/', views.add_placement, name='add_placement'),
    path('placements/<int:pk>/', views.placement_detail, name='placement_detail'),
    path('placements/<int:pk>/report/', views.report_placement, name='report_placement'),
    path('companies/', views.company_list, name='company_list'),
    path('companies/<int:pk>/', views.company_detail, name='company_detail'),
    path('recommendations/', views.recommendations_view, name='recommendations'),
    path('review/', views.review_queue, name='review_queue'),
    path('review/<int:pk>/', views.review_placement, name='review_placement'),
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
]
