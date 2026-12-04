from django.contrib.sessions.backends.db import SessionStore
from django.test import TransactionTestCase


# 実際のHTTP同時実行テストではない
class SessionChallengeConcurrencyTest(TransactionTestCase):
    def test_two_sessions_can_consume_same_challenge(self):
        # 最初のリクエストが使うセッションを作成
        original_session = SessionStore()
        original_session["registration_challenge"] = "test-challenge"
        original_session.save()

        session_key = original_session.session_key

        # 同じセッションを別々のリクエストとして読み込む
        session_a = SessionStore(session_key=session_key)
        session_b = SessionStore(session_key=session_key)

        # 両方が削除前のチャレンジを読み込んでいる状態にする
        self.assertEqual(
            session_a["registration_challenge"],
            "test-challenge",
        )
        self.assertEqual(
            session_b["registration_challenge"],
            "test-challenge",
        )

        # それぞれのリクエストでチャレンジを取得・削除
        challenge_a = session_a.pop("registration_challenge", None)
        challenge_b = session_b.pop("registration_challenge", None)

        # 両方が同じチャレンジを取得できてしまう
        self.assertEqual(challenge_a, "test-challenge")
        self.assertEqual(challenge_b, "test-challenge")

        # 各リクエストのセッション変更を保存
        session_a.save()
        session_b.save()
