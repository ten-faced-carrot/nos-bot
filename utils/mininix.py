# This is actually not the nix expression language, but it's close enough for...... basic shit. Like, we might? be JSON Compatible?

from __future__ import annotations
import sys

from dataclasses import dataclass
from pathlib import Path
from typing import Any


# ============================================================
# Lexer
# ============================================================

@dataclass
class Token:
    kind: str
    value: str
    line: int
    column: int


class ParseError(Exception):
    pass


class Lexer:
    """
    Lexer for the configuration language.

    Supported:
      - identifiers: foo, foo-bar, foo_bar, foo.bar
      - strings: "hello"
      - numbers: 123, 0x76
      - booleans: true, false
      - paths: ./foo/bar, ../foo
      - comments: #, //, /* ... */
      - punctuation: {} [] = ;
    """

    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1

    def tokenize(self) -> list[Token]:
        tokens = []

        while not self.eof():
            self.skip_whitespace_and_comments()

            if self.eof():
                break

            tokens.append(self.next_token())

        tokens.append(Token("EOF", "", self.line, self.column))
        return tokens

    def eof(self) -> bool:
        return self.pos >= len(self.text)

    def peek(self, offset: int = 0) -> str:
        p = self.pos + offset
        if p >= len(self.text):
            return ""
        return self.text[p]

    def advance(self) -> str:
        if self.eof():
            return ""

        ch = self.text[self.pos]
        self.pos += 1

        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return ch

    def skip_whitespace_and_comments(self):
        while not self.eof():
            # Whitespace
            if self.peek().isspace():
                self.advance()
                continue

            # # comment
            if self.peek() == "#":
                while not self.eof() and self.peek() != "\n":
                    self.advance()
                continue

            # // comment
            if self.peek() == "/" and self.peek(1) == "/":
                self.advance()
                self.advance()

                while not self.eof() and self.peek() != "\n":
                    self.advance()

                continue

            # /* ... */ comment
            if self.peek() == "/" and self.peek(1) == "*":
                self.advance()
                self.advance()

                while not self.eof():
                    if self.peek() == "*" and self.peek(1) == "/":
                        self.advance()
                        self.advance()
                        break

                    self.advance()
                else:
                    raise ParseError(
                        f"Unterminated comment at "
                        f"{self.line}:{self.column}"
                    )

                continue

            break

    def next_token(self) -> Token:
        line = self.line
        column = self.column
        ch = self.peek()

        # Strings
        if ch == '"':
            return self.read_string(line, column)

        # Punctuation
        punctuation = {
            "{": "LBRACE",
            "}": "RBRACE",
            "[": "LBRACKET",
            "]": "RBRACKET",
            "=": "EQUALS",
            ";": "SEMICOLON",
            ",": "COMMA",
        }

        if ch in punctuation:
            self.advance()
            return Token(punctuation[ch], ch, line, column)

        # Number
        if ch.isdigit():
            return self.read_number(line, column)

        # Path
        if ch == "." and self.peek(1) == "/":
            return self.read_path(line, column)

        if ch == "." and self.peek(1) == "." and self.peek(2) == "/":
            return self.read_path(line, column)

        # Identifier / keyword
        if self.is_identifier_start(ch):
            return self.read_identifier(line, column)

        raise ParseError(
            f"Unexpected character {ch!r} at {line}:{column}"
        )

    @staticmethod
    def is_identifier_start(ch: str) -> bool:
        return ch.isalpha() or ch in "_-"

    @staticmethod
    def is_identifier_char(ch: str) -> bool:
        return (
            ch.isalnum()
            or ch in "_-."
        )

    def read_identifier(self, line: int, column: int) -> Token:
        chars = []

        while not self.eof() and self.is_identifier_char(self.peek()):
            chars.append(self.advance())

        value = "".join(chars)

        if value in ("true", "false"):
            kind = "BOOLEAN"
        else:
            kind = "IDENT"

        return Token(kind, value, line, column)

    def read_number(self, line: int, column: int) -> Token:
        chars = []

        if self.peek() == "0" and self.peek(1).lower() == "x":
            chars.append(self.advance())
            chars.append(self.advance())

            while not self.eof() and (
                self.peek().isdigit()
                or self.peek().lower() in "abcdef"
            ):
                chars.append(self.advance())

        else:
            while not self.eof() and self.peek().isdigit():
                chars.append(self.advance())

        return Token(
            "NUMBER",
            "".join(chars),
            line,
            column,
        )

    def read_path(self, line: int, column: int) -> Token:
        chars = []

        while not self.eof():
            ch = self.peek()

            # Paths stop at configuration syntax.
            if ch.isspace() or ch in "{}[];=,":
                break

            chars.append(self.advance())

        return Token(
            "PATH",
            "".join(chars),
            line,
            column,
        )

    def read_string(self, line: int, column: int) -> Token:
        self.advance()  # opening "

        chars = []

        while not self.eof():
            ch = self.advance()

            if ch == '"':
                return Token(
                    "STRING",
                    "".join(chars),
                    line,
                    column,
                )

            if ch == "\\":
                if self.eof():
                    break

                escaped = self.advance()

                escapes = {
                    "n": "\n",
                    "r": "\r",
                    "t": "\t",
                    '"': '"',
                    "\\": "\\",
                }

                chars.append(escapes.get(escaped, escaped))
            else:
                chars.append(ch)

        raise ParseError(
            f"Unterminated string at {line}:{column}"
        )


# ============================================================
# Parser
# ============================================================

class Parser:
    def __init__(self, text: str):
        self.tokens = Lexer(text).tokenize()
        self.pos = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        token = self.current
        self.pos += 1
        return token

    def expect(self, kind: str) -> Token:
        if self.current.kind != kind:
            token = self.current
            raise ParseError(
                f"Expected {kind}, got {token.kind} "
                f"({token.value!r}) at "
                f"{token.line}:{token.column}"
            )

        return self.advance()

    def parse(self) -> dict[str, Any]:
        result = self.parse_object()

        if self.current.kind != "EOF":
            token = self.current
            raise ParseError(
                f"Unexpected token {token.value!r} "
                f"at {token.line}:{token.column}"
            )

        return result

    def parse_object(self) -> dict[str, Any]:
        self.expect("LBRACE")

        result = {}

        while self.current.kind != "RBRACE":
            if self.current.kind == "EOF":
                raise ParseError("Unexpected end of file")

            key = self.expect("IDENT").value

            self.expect("EQUALS")

            value = self.parse_value()

            # Optional semicolon.
            if self.current.kind == "SEMICOLON":
                self.advance()

            result[key] = value

        self.expect("RBRACE")

        return result

    def parse_value(self) -> Any:
        token = self.current

        if token.kind == "LBRACE":
            return self.parse_object()

        if token.kind == "LBRACKET":
            return self.parse_array()

        if token.kind == "STRING":
            self.advance()
            return token.value

        if token.kind == "PATH":
            self.advance()
            return token.value

        if token.kind == "NUMBER":
            self.advance()

            if token.value.lower().startswith("0x"):
                return int(token.value, 16)

            return int(token.value)

        if token.kind == "BOOLEAN":
            self.advance()
            return token.value == "true"

        if token.kind == "IDENT":
            self.advance()
            return token.value

        raise ParseError(
            f"Expected a value, got {token.kind} "
            f"({token.value!r}) at "
            f"{token.line}:{token.column}"
        )

    def parse_array(self) -> list[Any]:
        self.expect("LBRACKET")

        result = []

        while self.current.kind != "RBRACKET":
            if self.current.kind == "EOF":
                raise ParseError("Unexpected end of file in array")

            result.append(self.parse_value())

            # Commas are optional.
            if self.current.kind == "COMMA":
                self.advance()

        self.expect("RBRACKET")

        return result


# ============================================================
# Public API
# ============================================================

def parse_config(text: str) -> dict[str, Any]:
    """
    Parse a configuration string.
    """
    return Parser(text).parse()


def parse_file(filename: str | Path) -> dict[str, Any]:
    """
    Parse a configuration file.
    """
    filename = Path(filename)

    return parse_config(
        filename.read_text(encoding="utf-8")
    )


# ============================================================
# Example
# ============================================================

if __name__ == "__main__":
    cfg = parse_config(open(sys.argv[1]).read())

    print(cfg)