from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    Category, Comment, CommentLike, Favorite, Message, Notification, Post, User,
)

MAX_IMAGE_MB = settings.MAX_IMAGE_UPLOAD_SIZE // (1024 * 1024)


class ImageSizeValidationMixin:
    """Ограничивает размер загружаемого изображения."""

    def validate_image(self, value):
        if value and value.size > settings.MAX_IMAGE_UPLOAD_SIZE:
            raise serializers.ValidationError(
                f"Файл слишком большой (максимум {MAX_IMAGE_MB} МБ)."
            )
        return value


# ───────────────────────────── AUTH ─────────────────────────────

class RegisterSerializer(ImageSizeValidationMixin, serializers.ModelSerializer):
    """Регистрация нового пользователя."""

    email = serializers.EmailField(
        required=True,
        error_messages={
            "required": "Укажите email.",
            "blank": "Укажите email.",
            "invalid": "Введите корректный email.",
        },
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message="Пользователь с таким email уже существует.",
            )
        ],
    )
    password = serializers.CharField(
        write_only=True, required=True, validators=[validate_password]
    )
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = (
            "id", "username", "email",
            "password", "password2",
            "phone", "age", "avatar", "bio",
        )

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password": "Пароли не совпадают."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2")
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        try:
            with transaction.atomic():
                user.save()
        except IntegrityError:
            raise serializers.ValidationError(
                {"email": "Пользователь с таким email уже существует."}
            )
        return user


class LoginSerializer(serializers.Serializer):
    """Вход по username + password, возвращает JWT-токены."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if not user:
            raise serializers.ValidationError("Неверный логин или пароль.")
        if not user.is_active:
            raise serializers.ValidationError("Аккаунт заблокирован.")

        refresh = RefreshToken.for_user(user)
        return {
            "user_id": user.id,
            "username": user.username,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }


class LogoutSerializer(serializers.Serializer):
    """Refresh-токен для выхода из системы."""

    refresh = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    """Смена пароля авторизованным пользователем."""

    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password2 = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Старый пароль указан неверно.")
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password2"]:
            raise serializers.ValidationError({"new_password": "Пароли не совпадают."})
        return attrs

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


# ───────────────────────────── USER ─────────────────────────────

class UserShortSerializer(serializers.ModelSerializer):
    """Краткая информация об авторе (для вложения в посты/комментарии)."""

    class Meta:
        model = User
        fields = ("id", "username", "avatar")


class UserProfileSerializer(serializers.ModelSerializer):
    """Полный профиль пользователя (чтение)."""

    posts_count = serializers.IntegerField(source="posts.count", read_only=True)

    class Meta:
        model = User
        fields = (
            "id", "username", "email", "phone",
            "age", "avatar", "bio",
            "created_at", "posts_count",
        )
        read_only_fields = ("id", "created_at", "posts_count")


class UserPublicProfileSerializer(serializers.ModelSerializer):
    """Публичный профиль пользователя — без email, телефона и возраста."""

    posts_count = serializers.IntegerField(source="posts.count", read_only=True)

    class Meta:
        model = User
        fields = ("id", "username", "avatar", "bio", "created_at", "posts_count")
        read_only_fields = fields


class UserUpdateSerializer(ImageSizeValidationMixin, serializers.ModelSerializer):
    """Редактирование профиля (только своё)."""

    email = serializers.EmailField(
        required=True,
        error_messages={
            "required": "Укажите email.",
            "blank": "Укажите email.",
            "invalid": "Введите корректный email.",
        },
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message="Этот email уже занят.",
            )
        ],
    )

    class Meta:
        model = User
        fields = ("username", "email", "phone", "age", "avatar", "bio")


# ─────────────────────────── CATEGORY ───────────────────────────

class CategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = Category
        fields = ("id", "name", "slug")


# ──────────────────────────── POST ──────────────────────────────

class PostListSerializer(serializers.ModelSerializer):
    """Список постов — краткое представление."""

    author = UserShortSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    favorites_count = serializers.IntegerField(read_only=True)
    likes_count = serializers.IntegerField(read_only=True)
    comments_count = serializers.IntegerField(read_only=True)
    excerpt = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = (
            "id", "title", "text", "excerpt", "image", "author", "category",
            "status", "views", "favorites_count", "likes_count", "comments_count",
            "created_at",
        )

    def get_excerpt(self, obj) -> str:
        if obj.text:
            return obj.text[:200] + "..." if len(obj.text) > 200 else obj.text
        return ""


class PostDetailSerializer(serializers.ModelSerializer):
    """Детальный просмотр поста."""

    author = UserShortSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    favorites_count = serializers.IntegerField(read_only=True)
    likes_count = serializers.IntegerField(read_only=True)
    is_favorited = serializers.SerializerMethodField()
    favorite_id = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = (
            "id", "title", "text", "image", "author", "category",
            "status", "views", "favorites_count", "likes_count", "is_favorited",
            "favorite_id", "is_liked", "created_at", "updated_at",
        )

    def _get_favorite_id(self, obj):
        if not hasattr(self, "_favorite_ids"):
            self._favorite_ids = {}
        if obj.pk not in self._favorite_ids:
            request = self.context.get("request")
            favorite_id = None
            if request and request.user.is_authenticated:
                favorite = obj.favorited_by.filter(user=request.user).only("id").first()
                favorite_id = favorite.id if favorite else None
            self._favorite_ids[obj.pk] = favorite_id
        return self._favorite_ids[obj.pk]

    def get_favorite_id(self, obj) -> int | None:
        return self._get_favorite_id(obj)

    def get_is_favorited(self, obj) -> bool:
        return self._get_favorite_id(obj) is not None

    def get_is_liked(self, obj) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.liked_by.filter(user=request.user).exists()
        return False


class PostCreateUpdateSerializer(ImageSizeValidationMixin, serializers.ModelSerializer):
    """Создание и редактирование поста."""

    class Meta:
        model = Post
        fields = ("id", "title", "text", "image", "category", "status")

    def create(self, validated_data):
        validated_data["author"] = self.context["request"].user
        return super().create(validated_data)


# ─────────────────────────── COMMENT ────────────────────────────

class CommentSerializer(serializers.ModelSerializer):
    """Комментарий с вложенными ответами."""

    author = UserShortSerializer(read_only=True)
    replies = serializers.SerializerMethodField()
    likes_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "author", "parent", "text", "created_at", "replies", "likes_count", "is_liked")
        read_only_fields = ("id", "author", "created_at")

    def get_replies(self, obj) -> list[dict]:
        replies = list(obj.replies.all())
        if not replies:
            return []
        return CommentSerializer(replies, many=True, context=self.context).data

    def get_likes_count(self, obj) -> int:
        return obj.likes.count()

    def get_is_liked(self, obj) -> bool:
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.likes.filter(user=request.user).exists()
        return False

    def validate_parent(self, value):
        """Проверяем, что parent относится к тому же посту."""
        if value:
            post = self.context["view"].get_post()
            if value.post_id != post.id:
                raise serializers.ValidationError("Ответ должен быть к комментарию этого же поста.")
        return value

    def create(self, validated_data):
        validated_data["author"] = self.context["request"].user
        return super().create(validated_data)


# ─────────────────────────── FAVORITE ───────────────────────────

class FavoritePostSerializer(serializers.ModelSerializer):
    """Краткая информация о посте для избранного."""

    author = UserShortSerializer(read_only=True)

    class Meta:
        model = Post
        fields = ("id", "title", "text", "image", "author", "created_at")


class FavoriteSerializer(serializers.ModelSerializer):
    """Добавление/удаление поста из избранного."""

    post_detail = FavoritePostSerializer(source="post", read_only=True)

    class Meta:
        model = Favorite
        fields = ("id", "post", "post_detail", "created_at")
        read_only_fields = ("id", "created_at")

    def validate_post(self, value):
        if value.status != "published":
            raise serializers.ValidationError(
                "Нельзя добавить неопубликованный пост в избранное."
            )
        return value

    def validate(self, attrs):
        user = self.context["request"].user
        if Favorite.objects.filter(user=user, post=attrs["post"]).exists():
            raise serializers.ValidationError("Этот пост уже в избранном.")
        return attrs

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


# ─────────────────────────── MESSAGE ────────────────────────────

class MessageSerializer(serializers.ModelSerializer):
    """Личное сообщение между пользователями."""

    sender = UserShortSerializer(read_only=True)

    class Meta:
        model = Message
        fields = ("id", "sender", "recipient", "text", "created_at", "is_read")
        read_only_fields = ("id", "sender", "created_at", "is_read")

    def validate_recipient(self, value):
        user = self.context["request"].user
        if value == user:
            raise serializers.ValidationError("Нельзя отправить сообщение самому себе.")
        return value

    def create(self, validated_data):
        validated_data["sender"] = self.context["request"].user
        return super().create(validated_data)


class MessageListSerializer(serializers.ModelSerializer):
    """Список сообщений в диалоге (без вложенного sender для скорости)."""

    sender_username = serializers.CharField(source="sender.username", read_only=True)
    sender_id = serializers.IntegerField(source="sender.id", read_only=True)
    recipient_username = serializers.CharField(source="recipient.username", read_only=True)
    recipient_id = serializers.IntegerField(source="recipient.id", read_only=True)

    class Meta:
        model = Message
        fields = (
            "id", "sender_username", "sender_id", "recipient_username", "recipient_id",
            "text", "created_at", "is_read",
        )


class DialogSerializer(serializers.Serializer):
    """Сводка диалога: собеседник, последнее сообщение и число непрочитанных."""

    user_id = serializers.IntegerField()
    username = serializers.CharField()
    avatar = serializers.ImageField(read_only=True)
    last_message = serializers.CharField()
    last_message_at = serializers.DateTimeField()
    unread_count = serializers.IntegerField()


# ──────────────────────── NOTIFICATION ──────────────────────────

class NotificationSerializer(serializers.ModelSerializer):
    """Уведомление о лайке или комментарии к посту."""

    actor = UserShortSerializer(read_only=True)
    post_title = serializers.CharField(source="post.title", read_only=True)

    class Meta:
        model = Notification
        fields = (
            "id", "type", "actor", "post", "post_title",
            "comment", "is_read", "created_at",
        )
        read_only_fields = fields
