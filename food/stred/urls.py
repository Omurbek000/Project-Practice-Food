from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import RegisterView, WorkGroupViewSet, ProductEntryViewSet

router = DefaultRouter()
router.register(r'groups', WorkGroupViewSet, basename='groups')
router.register(r'products', ProductEntryViewSet, basename='products')

urlpatterns = [
    # Авторизация и регистрация
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Основной функционал API
    path('', include(router.urls)),
]