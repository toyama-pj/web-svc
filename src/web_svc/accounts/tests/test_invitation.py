from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone

from web_svc.accounts.models import Invitation, User


class InvitationModelTests(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(
            username="testuser",
            display_name="Test User",
        )

    def test_create_invitation(self) -> None:
        expires_at = timezone.now() + timedelta(days=7)

        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=expires_at,
        )

        self.assertEqual(invitation.created_by, self.user)
        self.assertEqual(invitation.token_hash, "a" * 64)
        self.assertEqual(invitation.used_by, None)
        self.assertEqual(invitation.used_at, None)
        self.assertEqual(invitation.revoked_at, None)

    def test_token_hash_must_be_unique(self) -> None:
        expires_at = timezone.now() + timedelta(days=7)

        Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=expires_at,
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.create(
                token_hash="a" * 64,
                created_by=self.user,
                expires_at=expires_at,
            )

    def test_token_hash_must_be_sha256_hex(self) -> None:
        expires_at = timezone.now() + timedelta(days=7)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.create(
                token_hash="g" * 64,
                created_by=self.user,
                expires_at=expires_at,
            )

    def test_token_hash_must_not_be_empty(self) -> None:
        expires_at = timezone.now() + timedelta(days=7)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.create(
                token_hash="",
                created_by=self.user,
                expires_at=expires_at,
            )

    def test_expires_at_must_be_after_created_at(self) -> None:
        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=timezone.now() + timedelta(days=7),
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.filter(pk=invitation.pk).update(
                expires_at=invitation.created_at,
            )

    def test_revoked_at_must_be_after_created_at(self) -> None:
        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=timezone.now() + timedelta(days=7),
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.filter(pk=invitation.pk).update(
                revoked_at=invitation.created_at,
            )

    def test_used_at_must_be_after_created_at(self) -> None:
        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=timezone.now() + timedelta(days=7),
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.filter(pk=invitation.pk).update(
                used_at=invitation.created_at,
            )

    def test_used_at_must_be_before_expires_at(self) -> None:
        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=timezone.now() + timedelta(days=7),
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.filter(pk=invitation.pk).update(
                used_at=invitation.expires_at,
            )

    def test_used_by_requires_used_at(self) -> None:
        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=timezone.now() + timedelta(days=7),
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.filter(pk=invitation.pk).update(
                used_by=self.user,
            )

    def test_invitation_cannot_be_used_and_revoked(self) -> None:
        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=timezone.now() + timedelta(days=7),
        )

        timestamp = invitation.created_at + timedelta(hours=1)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Invitation.objects.filter(pk=invitation.pk).update(
                used_at=timestamp,
                revoked_at=timestamp,
            )

    def test_created_by_cannot_be_deleted(self) -> None:
        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=timezone.now() + timedelta(days=7),
        )

        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_used_by_is_set_null_when_user_is_deleted(self) -> None:
        used_user = User.objects.create_user(
            username="useduser",
            display_name="Used User",
        )

        invitation = Invitation.objects.create(
            token_hash="a" * 64,
            created_by=self.user,
            expires_at=timezone.now() + timedelta(days=7),
        )

        Invitation.objects.filter(pk=invitation.pk).update(
            used_by=used_user,
            used_at=invitation.created_at + timedelta(hours=1),
        )

        used_user.delete()

        invitation.refresh_from_db()

        self.assertIsNone(invitation.used_by)
