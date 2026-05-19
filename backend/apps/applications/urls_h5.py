from django.urls import path

from .views_h5 import (
    H5ApplicationCreateView,
    H5CategoryListView,
    H5MyApplicationDetailView,
    H5MyApplicationListView,
    H5UploadView,
)

urlpatterns = [
    path("categories", H5CategoryListView.as_view()),
    path("upload", H5UploadView.as_view()),
    path("applications", H5ApplicationCreateView.as_view()),
    path("my-applications", H5MyApplicationListView.as_view()),
    path("my-applications/<int:pk>", H5MyApplicationDetailView.as_view()),
]
