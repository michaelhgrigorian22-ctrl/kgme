import shlex

SHELL_MARKS = frozenset("();<>|&")


def split_command(text: str) -> tuple[list[str], str]:
    lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError as error:
        return [], f"cannot be split: {error}"
    if any(word and set(word) <= SHELL_MARKS for word in words) or "\n" in text.strip():
        return [], "needs a shell"
    if not words:
        return [], "is empty"
    if "=" in words[0]:
        return [], "needs a shell"
    return shlex.split(text), ""
