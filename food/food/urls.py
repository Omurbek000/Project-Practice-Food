from django.contrib import admin
from django.urls import path, include
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

schema_view = get_schema_view(
   openapi.Info(
      title="Food Waste & Cost API",
      default_version='v1',
      description="Готовый API для расчета себестоимости продуктов с учетом отходов и групповым доступом",
   ),
   public=True,
   permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    # Главная страница фронтенда
    path('', TemplateView.as_view(template_name='index.html'), name='frontend'),
    
    # Исправленный путь к админке Django
    path('admin/', admin.site.urls), 
    
    # JWT авторизация
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Подключаем маршруты приложения stred
    path('api/', include('stred.urls')), 
    
    # Документация Swagger и Redoc
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]