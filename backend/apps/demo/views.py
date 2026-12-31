from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from . import acceso


class DemoView(APIView):
    """POST /auth/demo/: arma una copia de la empresa ficticia y entrega la sesión para entrar."""
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'demo'

    def post(self, request):
        try:
            usuario = acceso.crear()
        except acceso.DemoLlena:
            return Response({'detail': 'El modo demo está ocupado. Intente de nuevo más tarde.'},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        refresh = RefreshToken.for_user(usuario)
        return Response({'access': str(refresh.access_token), 'refresh': str(refresh)}, status=status.HTTP_201_CREATED)
