"""Recursive-descent parser producing an AST. No ``eval`` or ``exec`` is used.

Grammar, from lowest to highest precedence::

    expression     := additive EOF
    additive       := multiplicative (("+" | "-") multiplicative)*
    multiplicative := unary (("*" | "/" | "mod") unary | implicit unary)*
    unary          := ("+" | "-") unary | power
    power          := postfix ("^" unary)?          (right associative)
    postfix        := primary ("!" | "²" | "⁻¹")*
    primary        := NUMBER
                    | NAME                          (pi, e, ans)
                    | FUNCTION "(" args ")"
                    | "√" postfix
                    | "(" additive ")"

Notes on conventions (all covered by tests):

* ``-2^2`` is ``-(2^2) = -4`` because unary minus binds looser than ``^``.
* ``2^-1`` works because the exponent is parsed as a ``unary``.
* ``2^3^2`` is ``2^(3^2) = 512``.
* Implicit multiplication (``2π``, ``3(4+1)``, ``2sin(30)``, ``(1+1)(2)``)
  has the same precedence as ``×``, so ``1/2π`` is ``(1/2)·π``. A number
  directly after another operand (``(2)3``) is rejected as ambiguous.
"""

from __future__ import annotations

from .ast_nodes import BinaryOp, Call, Name, Node, Number, Postfix, UnaryOp
from .errors import ParseError
from .functions import CONSTANTS, FUNCTIONS
from .lexer import Token, TokenType, tokenize

_ADDITIVE = {TokenType.PLUS: "+", TokenType.MINUS: "-"}
_MULTIPLICATIVE = {TokenType.STAR: "*", TokenType.SLASH: "/", TokenType.MOD: "mod"}
_POSTFIX = {
    TokenType.BANG: "!",
    TokenType.SQUARE: "square",
    TokenType.RECIPROCAL: "reciprocal",
}
#: Tokens that may start an implicitly multiplied operand.
_IMPLICIT_START = {TokenType.IDENT, TokenType.LPAREN, TokenType.SQRT}


def parse(source: str) -> Node:
    """Parse *source* into an AST.

    Raises:
        ParseError: if the expression is empty or not well formed.
    """
    tokens = tokenize(source)
    if tokens[0].type is TokenType.EOF:
        raise ParseError("Enter an expression", 0)
    return _Parser(tokens).parse()


class _Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self._tokens = tokens
        self._index = 0

    # -- helpers -----------------------------------------------------------
    @property
    def _current(self) -> Token:
        return self._tokens[self._index]

    def _advance(self) -> Token:
        token = self._tokens[self._index]
        if token.type is not TokenType.EOF:
            self._index += 1
        return token

    def _expect(self, token_type: TokenType, message: str) -> Token:
        if self._current.type is not token_type:
            raise ParseError(message, self._current.position)
        return self._advance()

    # -- grammar -----------------------------------------------------------
    def parse(self) -> Node:
        node = self._additive()
        token = self._current
        if token.type is TokenType.RPAREN:
            raise ParseError("Unmatched closing bracket", token.position)
        if token.type is not TokenType.EOF:
            raise ParseError(f"Unexpected '{token.text}'", token.position)
        return node

    def _additive(self) -> Node:
        node = self._multiplicative()
        while self._current.type in _ADDITIVE:
            token = self._advance()
            right = self._multiplicative()
            node = BinaryOp(_ADDITIVE[token.type], node, right, token.position)
        return node

    def _multiplicative(self) -> Node:
        node = self._unary()
        while True:
            token = self._current
            if token.type in _MULTIPLICATIVE:
                self._advance()
                right = self._unary()
                node = BinaryOp(_MULTIPLICATIVE[token.type], node, right, token.position)
            elif token.type in _IMPLICIT_START:
                right = self._unary()
                node = BinaryOp("*", node, right, token.position)
            elif token.type is TokenType.NUMBER:
                raise ParseError("Missing operator before number", token.position)
            else:
                return node

    def _unary(self) -> Node:
        token = self._current
        if token.type in _ADDITIVE:
            self._advance()
            operand = self._unary()
            return UnaryOp(_ADDITIVE[token.type], operand)
        return self._power()

    def _power(self) -> Node:
        base = self._postfix()
        if self._current.type is TokenType.CARET:
            token = self._advance()
            exponent = self._unary()
            return BinaryOp("^", base, exponent, token.position)
        return base

    def _postfix(self) -> Node:
        node = self._primary()
        while self._current.type in _POSTFIX:
            token = self._advance()
            node = Postfix(_POSTFIX[token.type], node, token.position)
        return node

    def _primary(self) -> Node:
        token = self._current
        if token.type is TokenType.NUMBER:
            self._advance()
            assert token.value is not None
            return Number(token.value)
        if token.type is TokenType.LPAREN:
            self._advance()
            if self._current.type is TokenType.RPAREN:
                raise ParseError("Empty brackets", self._current.position)
            node = self._additive()
            self._expect(TokenType.RPAREN, "Missing closing bracket")
            return node
        if token.type is TokenType.SQRT:
            self._advance()
            return Call("sqrt", (self._postfix(),), token.position)
        if token.type is TokenType.IDENT:
            return self._identifier()
        if token.type is TokenType.EOF:
            raise ParseError("Expression is incomplete", token.position)
        if token.type is TokenType.RPAREN:
            raise ParseError("Unmatched closing bracket", token.position)
        raise ParseError(f"Unexpected '{token.text}'", token.position)

    def _identifier(self) -> Node:
        token = self._advance()
        name = token.text
        if name in CONSTANTS or name == "ans":
            return Name(name, token.position)
        spec = FUNCTIONS.get(name)
        if spec is None:
            raise ParseError(f"Unknown name '{name}'", token.position)
        self._expect(TokenType.LPAREN, f"Expected '(' after {spec.name}")
        if self._current.type is TokenType.RPAREN:
            raise ParseError(f"{spec.name} needs an argument", self._current.position)
        args = [self._additive()]
        while self._current.type is TokenType.COMMA:
            self._advance()
            args.append(self._additive())
        self._expect(TokenType.RPAREN, "Missing closing bracket")
        if not spec.min_args <= len(args) <= spec.max_args:
            raise ParseError(f"{spec.name} takes {spec.arity_text()}", token.position)
        return Call(spec.name, tuple(args), token.position)
