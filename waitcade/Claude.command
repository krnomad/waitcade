#!/bin/zsh -l
export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"
exec python3 "${0:A:h}/arcade.py" claude "$@"
