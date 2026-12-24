"""Small per-process catalog for standalone games. Select before loading game data."""

import argparse
import os


def language(value=None):
    code = value or os.getenv("WAITCADE_LANG") or "ko"
    if code == "auto":
        code = next(
            (os.environ[k] for k in ("LC_ALL", "LC_MESSAGES", "LANG") if os.getenv(k)), "ko"
        )
    return "en" if code.lower().replace("-", "_").split(".")[0].split("_")[0] == "en" else "ko"


def language_option(parser):
    parser.add_argument(
        "--lang",
        choices=("ko", "en", "auto"),
        help="한국어 / English / system locale"
        if language() == "ko"
        else "Korean / English / system locale",
    )


def configure_cli():
    """Game data includes localized labels, so set the catalog before its imports."""
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    language_option(parser)
    args, _ = parser.parse_known_args()
    if args.lang:
        os.environ["WAITCADE_LANG"] = language(args.lang)


def tr(source, *args):
    if language() == "en":
        from texts_en import MESSAGES

        source = MESSAGES.get(source, source)
    return source.format(*args) if args else source
