from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BrandViewSet, LoginView, LogoutView, MeView, TaskViewSet

router = DefaultRouter()
router.register(r"brands", BrandViewSet, basename="brand")
router.register(r"tasks", TaskViewSet, basename="task")

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("", include(router.urls)),
]
