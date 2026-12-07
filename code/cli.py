from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv


sys.path.insert(0, str(Path(__file__).resolve().parent))
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from osint_copilot.pipeline import analyze_target  # noqa: E402
from osint_copilot.reporting import result_to_json, result_to_markdown  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run an evidence-grounded OSINT report")
    parser.add_argument("target", help="Bare domain or public IP")
    parser.add_argument("--demo", action="store_true", help="Use the saved example.com fixture")
    parser.add_argument("--no-ai", action="store_true", help="Use deterministic reporting only")
    parser.add_argument("--backend", choices=["codex", "api", "none"], default="codex",
                        help="AI backend (default: codex, using local ChatGPT sign-in)")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")
    args = parser.parse_args()
    try:
        result = analyze_target(args.target, use_ai=not args.no_ai, ai_backend=args.backend,
                                demo_mode=args.demo)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(result_to_json(result) if args.json else result_to_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

