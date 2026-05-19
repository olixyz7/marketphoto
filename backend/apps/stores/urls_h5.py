from django.urls import path

from .views_h5 import H5AuthConfigView, H5LoginView, H5LogoutView, H5MeView, H5SetDefaultStoreView

urlpatterns = [
    path("auth/config", H5AuthConfigView.as_view()),
    path("auth/login", H5LoginView.as_view()),
    path("auth/logout", H5LogoutView.as_view()),
    path("me", H5MeView.as_view()),
    path("stores/default", H5SetDefaultStoreView.as_view()),
]
