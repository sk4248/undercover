"""Start the claims queue again from data/: uv run -m backend.reset."""

from backend import db


def main() -> None:
    """Reset the database and say what was loaded."""
    counts = db.reset()
    print(
        f"Loaded {counts['claims']} claims, {counts['policies']} policies "
        f"and {counts['customers']} customers."
    )


if __name__ == "__main__":
    main()
