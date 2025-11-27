// copy and mask buttons
document.addEventListener("DOMContentLoaded", function () {
    const copyBtn = document.getElementById("copyBtn");
    const maskBtn = document.getElementById("maskBtn");
    const pwdBox = document.getElementById("pwdBox");
    const randomQuick = document.getElementById("randomQuick");
    const lengthInput = document.getElementById("length");

    if (copyBtn && pwdBox) {
        copyBtn.addEventListener("click", function () {
            const text = pwdBox.innerText.trim();
            if (!text) return;
            navigator.clipboard.writeText(text).then(function () {
                copyBtn.innerText = "Copied ✔";
                setTimeout(() => copyBtn.innerText = "Copy", 1500);
            }).catch(() => {
                copyBtn.innerText = "Copy Failed";
                setTimeout(() => copyBtn.innerText = "Copy", 1500);
            });
        });
    }

    if (maskBtn && pwdBox) {
        let masked = false;
        let real = pwdBox.innerText;
        maskBtn.addEventListener("click", function () {
            if (!masked) {
                real = pwdBox.innerText;
                pwdBox.innerText = "*".repeat(real.length);
                maskBtn.innerText = "Unmask";
            } else {
                pwdBox.innerText = real;
                maskBtn.innerText = "Mask";
            }
            masked = !masked;
        });
    }

    if (randomQuick && lengthInput) {
        randomQuick.addEventListener("click", function () {
            // quick set length random then submit
            const n = Math.floor(Math.random() * 12) + 8; // 8..19
            lengthInput.value = n;
            document.getElementById("genForm").submit();
        });
    }
});
