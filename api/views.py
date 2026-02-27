from django.contrib.auth import logout
from django.db.models import Count
from rest_framework import permissions, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import Brand, Task
from .serializers import BrandSerializer, TaskSerializer


class BrandViewSet(viewsets.ModelViewSet):
    queryset = Brand.objects.all().annotate(task_count=Count("tasks"))
    serializer_class = BrandSerializer
    search_fields = ["name"]
    ordering_fields = ["id", "name", "task_count"]
    ordering = ["name"]


class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all().select_related("brand", "designer", "revision_of")
    serializer_class = TaskSerializer

    filterset_fields = ["brand", "status", "designer", "revision_of"]
    search_fields = ["task_name", "instructions", "brand__name"]
    ordering_fields = ["id", "given_at", "submitted_at", "points", "created_at", "updated_at"]
    ordering = ["-given_at"]

    @action(detail=True, methods=["get"])
    def revisions(self, request, pk=None):
        """
        GET /api/tasks/{id}/revisions/
        Returns all revisions of this task.
        """
        task = self.get_object()
        qs = task.revisions.all().select_related("brand", "designer", "revision_of").order_by("revision_no", "id")
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def originals(self, request):
        """
        GET /api/tasks/originals/
        Returns tasks that are NOT revisions (revision_of is null).
        """
        qs = self.get_queryset().filter(revision_of__isnull=True)
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = self.get_serializer(page, many=True)
            return self.get_paginated_response(ser.data)
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=False, methods=["get"])
    def only_revisions(self, request):
        """
        GET /api/tasks/only_revisions/
        Returns tasks that ARE revisions.
        """
        qs = self.get_queryset().filter(revision_of__isnull=False)
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = self.get_serializer(page, many=True)
            return self.get_paginated_response(ser.data)
        return Response(self.get_serializer(qs, many=True).data)


class LoginView(ObtainAuthToken):
    """
    POST /api/auth/login/
    body: {"username": "...", "password": "..."}
    """

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        token = Token.objects.select_related("user").get(key=response.data["token"])
        return Response(
            {
                "token": token.key,
                "user_id": token.user_id,
                "username": token.user.get_username(),
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        Token.objects.filter(user=request.user).delete()
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return Response(
            {
                "id": request.user.id,
                "username": request.user.get_username(),
                "email": request.user.email,
            }
        )
