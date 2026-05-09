from django.urls import path
from . import views

urlpatterns = [
    path('response/', views.ai_response, name='ai_response'),
    path('history/<str:session_id>/', views.get_history, name='chat_history'),
    path('', views.ai_response, name='home'),
]