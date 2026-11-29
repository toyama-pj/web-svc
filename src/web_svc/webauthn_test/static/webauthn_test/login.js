function base64urlToBuffer(base64url) {
    const base64 = base64url.replace(/-/g, "+").replace(/_/g, "/");
    const binary = atob(base64);
    const bytes = Uint8Array.from(binary, (char) => char.charCodeAt(0));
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

const loginButton = document.getElementById("login-button");

if (!loginButton) {
    console.error("ログインボタンが見つかりません。");
} else {
    loginButton.addEventListener("click", async () => {

        try {
            const response = await fetch("/webauthn-test/login/options/");

            if (!response.ok) {
                throw new Error("認証オプションの取得に失敗しました。");
            }

            const options = await response.json();

            options.challenge = base64urlToBuffer(options.challenge);

            const credential = await navigator.credentials.get({
                publicKey: options,
            });

            const credentialJSON = credential.toJSON();

            const completeResponse = await fetch(
                "/webauthn-test/login/complete/",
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
                throw new Error(result.error || "ログインに失敗しました。");
            }

            if (result.authenticated) {
                window.location.href = "/webauthn-test/dashboard/";
            }
        } catch (error) {
            console.error("パスキーログインに失敗しました:", error);
        }
    });
}