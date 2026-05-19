from django.urls import path

from .views import AdminLoginView

urlpatterns = [
    path("admin/auth/login", AdminLoginView.as_view()),
]
