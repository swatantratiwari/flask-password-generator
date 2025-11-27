 #!/usr/bin/env python3
"""
Password Generator CLI — Colorful Terminal UI using Rich
- Keeps all previous functionality (argparse flags)
- If run without args, opens an interactive Rich prompt
- Shows colored panels, tables, and strength badges
"""

import secrets
import string
import argparse
from math import log2

# Rich for colorful UI
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.prompt import Prompt, Confirm, IntPrompt

# Optional clipboard
try:
    import pyperclip
    HAS_PYPERCLIP = True
except Exception:
    HAS_PYPERCLIP = False

console = Console()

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
        raise ValueError("Character set is empty. Enable at least one class (lower/upper/digits/special).")
    return charset


def generate_password(length: int, charset: str) -> str:
    return "".join(secrets.choice(charset) for _ in range(length))


def estimate_entropy(password: str, charset_size: int) -> float:
    if charset_size <= 0:
        return 0.0
    return len(password) * log2(charset_size)


def strength_label_and_color(entropy_bits: float):
    """Return (label, color) for given entropy bits."""
    if entropy_bits < 28:
        return "Very Weak", "bold red"
    if entropy_bits < 36:
        return "Weak", "red"
    if entropy_bits < 60:
        return "Moderate", "yellow"
    if entropy_bits < 80:
        return "Strong", "green"
    return "Very Strong", "bold green"


def save_password(password: str, label: str = None, filepath: str = "passwords.txt"): # pyright: ignore[reportArgumentType]
    entry = password if not label else f"{label} : {password}"
    with open(filepath, "a", encoding="utf-8") as f:
        f.write(entry + "\n")
    return filepath


def parse_args():
    p = argparse.ArgumentParser(description="Secure Password Generator (Colorful UI)")
    p.add_argument("-n", "--length", type=int, default=None, help="Password length (default 16 when interactive)")
    p.add_argument("--no-lower", action="store_true", help="Exclude lowercase letters")
    p.add_argument("--no-upper", action="store_true", help="Exclude uppercase letters")
    p.add_argument("--no-digits", action="store_true", help="Exclude digits")
    p.add_argument("--no-special", action="store_true", help="Exclude special characters")
    p.add_argument("--no-ambiguous", action="store_true", help="Exclude ambiguous characters like 0,O,1,l")
    p.add_argument("--copy", action="store_true", help="Copy the generated password to clipboard (requires pyperclip)")
    p.add_argument("--save", nargs="?", const="(unspecified)", help="Save the password to passwords.txt with optional label")
    p.add_argument("--non-interactive", action="store_true", help="Run purely non-interactive even if no args supplied")
    return p.parse_args()


def interactive_prompt():
    console.print(Panel.fit("[bold cyan]Password Generator — Interactive Mode[/bold cyan]\nChoose options below", subtitle="Use arrows/typing", padding=(1, 2)))

    length = IntPrompt.ask("Password length", default=16)
    use_lower = Confirm.ask("Include lowercase letters?", default=True)
    use_upper = Confirm.ask("Include uppercase letters?", default=True)
    use_digits = Confirm.ask("Include digits?", default=True)
    use_special = Confirm.ask("Include special characters?", default=True)
    exclude_ambiguous = Confirm.ask("Exclude ambiguous characters (0,O,1,l)?", default=False)
    do_copy = Confirm.ask("Copy password to clipboard if available?", default=False)
    do_save = Confirm.ask("Save password to passwords.txt?", default=False)
    save_label = None
    if do_save:
        save_label = Prompt.ask("Optional label for this password (press Enter to skip)", default="")

    # Normalize label
    save_label = save_label if save_label.strip() else None # pyright: ignore[reportOptionalMemberAccess]

    return {
        "length": length,
        "use_lower": use_lower,
        "use_upper": use_upper,
        "use_digits": use_digits,
        "use_special": use_special,
        "exclude_ambiguous": exclude_ambiguous,
        "copy": do_copy,
        "save": save_label
    }


def show_summary_table(length, charset_size, entropy_bits, strength_label, strength_color, params):
    table = Table.grid(expand=False)
    table.add_column(justify="left")
    table.add_column(justify="right")
    table.add_row("[bold]Length[/bold]", str(length))
    table.add_row("[bold]Charset size[/bold]", str(charset_size))
    table.add_row("[bold]Entropy (bits)[/bold]", f"{entropy_bits:.1f}")
    table.add_row("[bold]Strength[/bold]", f"[{strength_color}]{strength_label}[/{strength_color}]")
    table.add_row("[bold]Options[/bold]", ", ".join(params))
    console.print(Panel(table, title="Password Summary", padding=(1, 2)))


def main():
    args = parse_args()

    # If no CLI args provided and user didn't force non-interactive -> interactive mode
    has_cli_flags = any([
        args.length is not None,
        args.no_lower,
        args.no_upper,
        args.no_digits,
        args.no_special,
        args.no_ambiguous,
        args.copy,
        args.save is not None
    ])

    if not has_cli_flags and not args.non_interactive:
        cfg = interactive_prompt()
        length = cfg["length"]
        use_lower = cfg["use_lower"]
        use_upper = cfg["use_upper"]
        use_digits = cfg["use_digits"]
        use_special = cfg["use_special"]
        exclude_ambiguous = cfg["exclude_ambiguous"]
        do_copy = cfg["copy"]
        save_label = cfg["save"]
    else:
        # Non-interactive: read from args (fallbacks)
        length = args.length if args.length is not None else 16
        use_lower = not args.no_lower
        use_upper = not args.no_upper
        use_digits = not args.no_digits
        use_special = not args.no_special
        exclude_ambiguous = args.no_ambiguous
        do_copy = args.copy
        save_label = args.save if args.save != "(unspecified)" else None

    # Validate length
    if length <= 0:
        console.print("[bold red]Error:[/bold red] Length must be a positive integer.")
        return

    try:
        charset = build_charset(use_lower, use_upper, use_digits, use_special, exclude_ambiguous)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        return

    pwd = generate_password(length, charset)
    entropy_bits = estimate_entropy(pwd, len(set(charset)))
    label, color = strength_label_and_color(entropy_bits)

    # Header
    header = Text("🔐 Secure Password Generator", style="bold white on blue")
    console.print(Panel(header, expand=False))

    # Show parameters used
    params = []
    if use_lower: params.append("lower")
    if use_upper: params.append("upper")
    if use_digits: params.append("digits")
    if use_special: params.append("special")
    if exclude_ambiguous: params.append("no-ambig")

    param_str = ", ".join(params) if params else "none"

    # Result panel with colored password (masked length visible)
    pwd_text = Text(pwd, style="bold")
    # To avoid passwords being too bright on some terminals, show it in a panel
    console.print(Panel(pwd_text, title="[bold]Generated Password[/bold]", subtitle=f"Length {len(pwd)}", padding=(1, 2)))

    # Summary table
    show_summary_table(len(pwd), len(set(charset)), entropy_bits, label, color, params if params else ["none"])

    # Actions
    if do_copy:
        if not HAS_PYPERCLIP:
            console.print("[yellow]pyperclip not installed. Clipboard copy not available.[/yellow]")
            console.print("[cyan]Install with: pip install pyperclip[/cyan]")
        else:
            try:
                pyperclip.copy(pwd)
                console.print("[green]Password copied to clipboard.[/green]")
            except Exception as ex:
                console.print(f"[red]Failed to copy to clipboard:[/red] {ex}")

    if save_label is not None or (hasattr(args, "save") and args.save is not None):
        # If save_label is None and args.save was provided as empty, treat as unspecified -> still save without label
        label_used = save_label if save_label is not None else None
        path = save_password(pwd, label_used) # pyright: ignore[reportArgumentType]
        console.print(f"[green]Saved password to:[/green] [bold]{path}[/bold]")

    console.print("\n[dim]Tip: Run with --help to view CLI options.[/dim]")


if __name__ == "__main__":
    main()
