from django.db import IntegrityError, transaction
from django.test import TestCase

from web_svc.accounts.models import User


class UserModelTests(TestCase):
    def test_create_user(self) -> None:
        user = User.objects.create_user(
            username="testuser",
            display_name="Test User",
        )

        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.display_name, "Test User")
        self.assertFalse(user.has_usable_password())

    def test_username_must_be_unique(self) -> None:
        User.objects.create_user(
            username="testuser",
            display_name="Test User",
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(
                username="testuser",
                display_name="Another User",
            )

    def test_email_can_be_blank(self) -> None:
        user = User.objects.create_user(
            username="testuser",
            display_name="Test User",
            email="",
        )

        self.assertEqual(user.email, "")

    def test_email_does_not_need_to_be_unique(self) -> None:
        User.objects.create_user(
            username="user1",
            display_name="User One",
            email="same@example.com",
        )

        user2 = User.objects.create_user(
            username="user2",
            display_name="User Two",
            email="same@example.com",
        )

        self.assertEqual(user2.email, "same@example.com")
