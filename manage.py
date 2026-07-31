#!/usr/bin/env python
import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError("Django를 설치하지 못했습니다. pip install -r requirements.txt를 실행하세요.") from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
