import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    display_name = models.CharField(
        max_length=150,
    )

    email = models.EmailField(
        blank=True,
    )


class Invitation(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    token_hash = models.CharField(
        max_length=64,
        unique=True,
    )

    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="created_invitations",
    )

    expires_at = models.DateTimeField()

    used_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="used_invitations",
    )

    used_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    revoked_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self) -> str:
        return str(self.id)

    class Meta:
        constraints = [
            # 有効期限は発行日時より後でなければならない
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("created_at")),
                name="invitation_expires_after_created",
            ),
            # 失効日時は発行日時より後でなければならない
            models.CheckConstraint(
                condition=(
                    models.Q(revoked_at__isnull=True)
                    | models.Q(revoked_at__gt=models.F("created_at"))
                ),
                name="invitation_revoked_after_created",
            ),
            # 使用日時は発行日時より後でなければならない
            models.CheckConstraint(
                condition=(
                    models.Q(used_at__isnull=True)
                    | models.Q(used_at__gt=models.F("created_at"))
                ),
                name="invitation_used_after_created",
            ),
            # 使用日時は有効期限以前でなければならない
            models.CheckConstraint(
                condition=(
                    models.Q(used_at__isnull=True)
                    | models.Q(used_at__lt=models.F("expires_at"))
                ),
                name="invitation_used_before_expires",
            ),
            # 使用日時が未設定なら、使用者も未設定でなければならない
            models.CheckConstraint(
                condition=(
                    models.Q(used_at__isnull=False) | models.Q(used_by__isnull=True)
                ),
                name="invitation_used_by_requires_used_at",
            ),
            # 使用済みと失効済みは同時に成立しない
            models.CheckConstraint(
                condition=(
                    models.Q(used_at__isnull=True) | models.Q(revoked_at__isnull=True)
                ),
                name="invitation_cannot_be_used_and_revoked",
            ),
            # 招待コードのハッシュ値は空であってはいけない
            models.CheckConstraint(
                condition=~models.Q(token_hash=""),
                name="invitation_token_hash_not_empty",
            ),
            # トークンハッシュはSHA-256, 64文字固定で固定する（PostgreSQLで使うことが前提）
            models.CheckConstraint(
                condition=models.Q(token_hash__regex=r"^[0-9a-f]{64}$"),
                name="invitation_token_hash_sha256_format",
            ),
        ]
