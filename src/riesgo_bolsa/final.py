"""Guard of the one-shot final evaluation, already executed on 2026-12-22."""

from __future__ import annotations


def main() -> None:
    raise SystemExit(
        "The reserved final evaluation was executed once on 2026-12-22 with the code of commit "
        "82184d7. Its result is reports/tables/final_reserved_24m.csv and it is never repeated. "
        "See docs/final.md."
    )


if __name__ == "__main__":
    main()
