from flask import Flask, render_template, request, redirect, url_for, flash
import secrets
import string
from math import log2
import os

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # used for flash messages

# configurable
PASSWORDS_FILE = "passwords.txt"
AMBIGUOUS = set("O0oIl1")
CHAR_SETS = {
    "lower": string.ascii_lowercase,
    "upper": string.ascii_uppercase,
    "digits": string.digits,
    "special": "!@#$%^&*()-_=+[]{};:,.<>?/|~"
}


def build_charset(use_lower=True, use_upper=True, use_digits=True, use_special=True, exclude_ambiguous=False):
    parts = []
    if use_lower:
        parts.append(CHAR_SETS["lower"])
    if use_upper:
        parts.append(CHAR_SETS["upper"])
    if use_digits:
        parts.append(CHAR_SETS["digits"])
    if use_special:
        parts.append(CHAR_SETS["special"])

    charset = "".join(parts)
    if exclude_ambiguous:
        charset = "".join(ch for ch in charset if ch not in AMBIGUOUS)
    if not charset:
        raise ValueError("Empty character set: enable at least one class.")
    return charset


def generate_password(length: int, charset: str) -> str:
    return "".join(secrets.choice(charset) for _ in range(length))


def estimate_entropy(password: str, charset_size: int) -> float:
    if charset_size <= 0:
        return 0.0
    return len(password) * log2(charset_size)


def strength_label(entropy_bits: float) -> str:
    if entropy_bits < 28:
        return "Very Weak"
    if entropy_bits < 36:
        return "Weak"
    if entropy_bits < 60:
        return "Moderate"
    if entropy_bits < 80:
        return "Strong"
    return "Very Strong"


def save_password(password: str, label: str = None, filepath: str = PASSWORDS_FILE): # type: ignore
    entry = password if not label else f"{label} : {password}"
    # ensure directory exists and file writable
    with open(filepath, "a", encoding="utf-8") as f:
        f.write(entry + "\n")
    return filepath


@app.route("/", methods=["GET", "POST"])
def index():
    # default options
    defaults = {
        "length": 16,
        "use_lower": True,
        "use_upper": True,
        "use_digits": True,
        "use_special": True,
        "exclude_ambiguous": False,
        "save": False,
        "label": ""
    }

    if request.method == "POST":
        try:
            length = int(request.form.get("length", defaults["length"]))
        except ValueError:
            flash("Length must be a number.", "error")
            return redirect(url_for("index"))

        use_lower = request.form.get("lower") == "on"
        use_upper = request.form.get("upper") == "on"
        use_digits = request.form.get("digits") == "on"
        use_special = request.form.get("special") == "on"
        exclude_ambiguous = request.form.get("no_ambig") == "on"
        to_save = request.form.get("save") == "on"
        label = request.form.get("label", "").strip() or None

        if length <= 0:
            flash("Length must be a positive integer.", "error")
            return redirect(url_for("index"))

        try:
            charset = build_charset(use_lower, use_upper, use_digits, use_special, exclude_ambiguous)
        except ValueError as e:
            flash(str(e), "error")
            return redirect(url_for("index"))

        password = generate_password(length, charset)
        entropy = estimate_entropy(password, len(set(charset)))
        strength = strength_label(entropy)

        if to_save:
            try:
                save_password(password, label) # type: ignore
                flash(f"Saved password to {PASSWORDS_FILE}", "success")
            except Exception as e:
                flash(f"Failed to save password: {e}", "error")

        # render with result
        return render_template(
            "index.html",
            result=password,
            length=length,
            charset_size=len(set(charset)),
            entropy=entropy,
            strength=strength,
            use_lower=use_lower,
            use_upper=use_upper,
            use_digits=use_digits,
            use_special=use_special,
            exclude_ambiguous=exclude_ambiguous,
            save=to_save,
            label=label or ""
        )

    # GET — show defaults
    return render_template("index.html", **defaults)


if __name__ == "__main__":
    # run on http://127.0.0.1:5000
    app.run(debug=True)
