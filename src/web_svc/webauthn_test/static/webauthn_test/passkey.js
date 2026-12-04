function base64urlToBuffer(base64url) {
    const base64 = base64url
        .replace(/-/g, "+")
        .replace(/_/g, "/");

    const binary = atob(base64);
    const bytes = Uint8Array.from(binary, (char) =>
        char.charCodeAt(0)
    );

    return bytes.buffer;
}

function getCookie(name) {
    const cookies = document.cookie.split(";");

    for (const cookie of cookies) {
        const [key, ...value] = cookie.trim().split("=");

        if (key === name) {
            return decodeURIComponent(value.join("="));
        }
    }

    return null;
}

const registerButton = document.getElementById("register-button");

if (!registerButton) {
    console.error("登録ボタンが見つかりません。");
} else {
    registerButton.addEventListener("click", async () => {

        try {
            const response = await fetch("/webauthn-test/register/options/");

            if (!response.ok) {
                throw new Error("登録オプションの取得に失敗しました。");
            }

            const options = await response.json();

            // Base64URLからArrayBufferに変換
            options.challenge = base64urlToBuffer(options.challenge);
            options.user.id = base64urlToBuffer(options.user.id);

            const credential = await navigator.credentials.create({
                publicKey: options,
            });

            const credentialJSON = credential.toJSON();

            const completeResponse = await fetch(
                "/webauthn-test/register/complete/",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": getCookie("csrftoken"),
                    },
                    body: JSON.stringify(credentialJSON),
                }
            );

            const result = await completeResponse.json();

            if (!completeResponse.ok) {
                throw new Error(result.error || "パスキーの登録に失敗しました。");
            }

            if (result.created) {
                window.location.href = "/webauthn-test/dashboard/";
            }

        } catch (error) {
            console.error("パスキー登録に失敗しました:", error);
        }
    });
}
