"""API Views for OmixFlow Accounts, Organizations, and Profiles."""

from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from apps.accounts.models import Organization, UserProfile
from apps.accounts.serializers import (
    OrganizationSerializer,
    UserProfileSerializer,
    UserSummarySerializer,
)


class LoginView(APIView):
    """Authenticates a scientist and returns an API token and profile."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username_or_email = request.data.get("username", "").strip()
        password = request.data.get("password", "")

        if not username_or_email or not password:
            return Response(
                {"error": "Both username (or email) and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Allow logging in with email
        actual_username = username_or_email
        if "@" in username_or_email:
            user_by_email = User.objects.filter(email__iexact=username_or_email).first()
            if user_by_email:
                actual_username = user_by_email.username

        user = authenticate(username=actual_username, password=password)
        if not user:
            return Response(
                {"error": "Invalid credentials. Please check your username and password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token, _ = Token.objects.get_or_create(user=user)
        profile, _ = UserProfile.objects.get_or_create(user=user)

        return Response({
            "token": token.key,
            "user": UserSummarySerializer(user).data,
            "profile": UserProfileSerializer(profile).data,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
        })


class SignupView(APIView):
    """Registers a new researcher with an ORCID and profile, returning an auth token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        data = request.data
        username = data.get("username", "").strip()
        email = data.get("email", "").strip()
        password = data.get("password", "")
        first_name = data.get("first_name", "").strip()
        last_name = data.get("last_name", "").strip()
        institution = data.get("institution", "").strip()
        orcid_id = data.get("orcid_id", "").strip() or None
        bio = data.get("bio", "").strip()
        research_topics = data.get("research_topics", [])

        if not username or not email or not password:
            return Response(
                {"error": "Username, email, and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if User.objects.filter(username__iexact=username).exists():
            return Response(
                {"error": f"Username '{username}' is already registered."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if User.objects.filter(email__iexact=email).exists():
            return Response(
                {"error": f"Email address '{email}' is already in use."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if orcid_id and UserProfile.objects.filter(orcid_id=orcid_id).exists():
            return Response(
                {"error": f"ORCID '{orcid_id}' is already associated with another profile."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Create User
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )

        # Create Profile
        profile = UserProfile.objects.create(
            user=user,
            orcid_id=orcid_id,
            institution=institution or "Independent Researcher",
            bio=bio,
            research_topics=research_topics if isinstance(research_topics, list) else [],
            is_verified_researcher=bool(orcid_id),
        )

        token = Token.objects.create(user=user)

        return Response(
            {
                "token": token.key,
                "user": UserSummarySerializer(user).data,
                "profile": UserProfileSerializer(profile).data,
                "is_staff": user.is_staff,
                "is_superuser": user.is_superuser,
            },
            status=status.HTTP_201_CREATED,
        )


class MeView(APIView):
    """Returns the current authenticated user or 401 if unauthenticated."""

    def get(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"authenticated": False, "error": "Not authenticated"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        token, _ = Token.objects.get_or_create(user=request.user)

        return Response({
            "authenticated": True,
            "token": token.key,
            "user": UserSummarySerializer(request.user).data,
            "profile": UserProfileSerializer(profile).data,
            "is_staff": request.user.is_staff,
            "is_superuser": request.user.is_superuser,
        })


class LogoutView(APIView):
    """Invalidates the caller's auth token."""

    def post(self, request):
        if request.user.is_authenticated:
            Token.objects.filter(user=request.user).delete()
        return Response({"message": "Successfully logged out of OmixFlow."})


class OrganizationViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for exploring research organizations and consortia."""

    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"


class ProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing scientist profiles."""

    queryset = UserProfile.objects.select_related("user").all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.AllowAny]

    @action(detail=False, methods=["get"], permission_classes=[permissions.AllowAny])
    def me(self, request):
        """Returns the currently authenticated user's profile, or a guest profile."""
        if request.user.is_authenticated:
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            return Response(UserProfileSerializer(profile).data)
        
        # Guest representation for Hub exploration
        return Response({
            "is_authenticated": False,
            "guest": True,
            "message": "Explore OmixFlow Hub as a guest researcher.",
        })

