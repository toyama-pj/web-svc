import json

from django.contrib.auth import (
    get_user_model,
    login as auth_login,
    logout as auth_logout,
)
from django.contrib.auth.decorators import login_required
from django.contrib.sessions.backends.base import SessionBase
from django.core.exceptions import ObjectDoesNotExist
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url, options_to_json
from webauthn.helpers.exceptions import (
    InvalidAuthenticationResponse,
    InvalidRegistrationResponse,
)
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from web_svc.webauthn_test.models import TestCredential

User = get_user_model()


class SessionHttpRequest(HttpRequest):
    session: SessionBase


def index(request: HttpRequest) -> HttpResponse:
    return render(request, "webauthn_test/index.html")


def register(request: SessionHttpRequest) -> HttpResponse:
    if request.method == "POST":
        username = request.POST.get("username", "").strip()

        if not username:
            return render(
                request,
                "webauthn_test/register.html",
                {"error": "ユーザー名を入力してください。"},
            )

        if User.objects.filter(username=username).exists():
            return render(
                request,
                "webauthn_test/register.html",
                {"error": "このユーザー名は既に使用されています。"},
            )

        request.session["registration_username"] = username

        return render(
            request,
            "webauthn_test/passkey.html",
        )

    return render(request, "webauthn_test/register.html")


def passkey_register_options(
    request: SessionHttpRequest,
) -> HttpResponse:
    username = request.session.get("registration_username")

    if not username:
        return HttpResponse("新規登録からやり直してください。", status=400)

    options = generate_registration_options(
        rp_id="localhost",
        rp_name="web-svc",
        user_name=username,
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.REQUIRED,
            user_verification=UserVerificationRequirement.REQUIRED,
        ),
    )

    request.session["registration_challenge"] = bytes_to_base64url(
        options.challenge,
    )

    return HttpResponse(options_to_json(options), content_type="application/json")


@require_POST
def passkey_register(
    request: SessionHttpRequest,
) -> JsonResponse:
    username = request.session.get("registration_username")
    challenge = request.session.pop("registration_challenge", None)

    if not username or not challenge:
        return JsonResponse(
            {"error": "新規登録からやり直してください。"},
            status=400,
        )

    try:
        credential = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse(
            {"error": "不正なJSONです。"},
            status=400,
        )

    if not isinstance(credential, dict):
        return JsonResponse(
            {"error": "不正な登録データです。"},
            status=400,
        )

    try:
        verification = verify_registration_response(
            credential=credential,
            expected_challenge=base64url_to_bytes(challenge),
            expected_rp_id="localhost",
            expected_origin="http://localhost:8000",
            require_user_verification=True,
        )
    except InvalidRegistrationResponse:
        return JsonResponse(
            {"error": "パスキーの登録検証に失敗しました。"},
            status=400,
        )

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                username=username,
            )

            TestCredential.objects.create(
                user=user,
                credential_id=verification.credential_id,
                public_key=verification.credential_public_key,
                sign_count=verification.sign_count,
            )
    except IntegrityError:
        return JsonResponse(
            {"error": "ユーザーまたはパスキーが既に登録されています。"},
            status=409,
        )

    request.session.pop("registration_username", None)

    auth_login(
        request,
        user,
        backend="django.contrib.auth.backends.ModelBackend",
    )

    return JsonResponse(
        {
            "verified": True,
            "created": True,
            "username": user.username,
            "credential_id": bytes_to_base64url(
                verification.credential_id,
            ),
        },
    )


def login(request: HttpRequest) -> HttpResponse:
    return render(request, "webauthn_test/login.html")


def passkey_login_options(
    request: SessionHttpRequest,
) -> HttpResponse:
    options = generate_authentication_options(
        rp_id="localhost",
        user_verification=UserVerificationRequirement.REQUIRED,
    )

    request.session["authentication_challenge"] = bytes_to_base64url(
        options.challenge,
    )

    return HttpResponse(
        options_to_json(options),
        content_type="application/json",
    )


@require_POST
def passkey_login(
    request: SessionHttpRequest,
) -> JsonResponse:
    challenge = request.session.pop("authentication_challenge", None)

    if not challenge:
        return JsonResponse(
            {"error": "ログインを最初からやり直してください。"},
            status=400,
        )

    try:
        credential = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse(
            {"error": "不正なJSONです。"},
            status=400,
        )

    if not isinstance(credential, dict):
        return JsonResponse(
            {"error": "不正な認証データです。"},
            status=400,
        )

    try:
        credential_id = base64url_to_bytes(credential["rawId"])
    except (KeyError, TypeError, ValueError):
        return JsonResponse(
            {"error": "Credential IDが不正です。"},
            status=400,
        )

    try:
        stored_credential = TestCredential.objects.select_related("user").get(
            credential_id=credential_id,
        )
    except ObjectDoesNotExist:
        return JsonResponse(
            {"error": "登録されていないパスキーです。"},
            status=400,
        )

    try:
        verification = verify_authentication_response(
            credential=credential,
            expected_challenge=base64url_to_bytes(challenge),
            expected_rp_id="localhost",
            expected_origin="http://localhost:8000",
            credential_public_key=stored_credential.public_key,
            credential_current_sign_count=stored_credential.sign_count,
            require_user_verification=True,
        )
    except InvalidAuthenticationResponse:
        return JsonResponse(
            {"error": "パスキーの認証検証に失敗しました。"},
            status=400,
        )

    if not stored_credential.user.is_active:
        return JsonResponse(
            {"error": "このアカウントは無効です。"},
            status=403,
        )

    stored_credential.sign_count = verification.new_sign_count
    stored_credential.save(update_fields=["sign_count"])

    auth_login(
        request,
        stored_credential.user,
        backend="django.contrib.auth.backends.ModelBackend",
    )

    return JsonResponse(
        {
            "verified": True,
            "authenticated": True,
            "username": stored_credential.user.username,
        },
    )


@login_required(login_url="webauthn_test:login")
def dashboard(request: HttpRequest) -> HttpResponse:
    return render(request, "webauthn_test/dashboard.html")


@require_POST
def logout(request: HttpRequest) -> HttpResponse:
    auth_logout(request)
    return redirect("webauthn_test:index")
