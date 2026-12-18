"""Abstract syntax tree produced by the parser and consumed by the evaluator."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Number:
    value: float


@dataclass(frozen=True, slots=True)
class Name:
    """A named value: a constant such as ``pi`` or the previous answer ``ans``."""

    name: str
    position: int


@dataclass(frozen=True, slots=True)
class UnaryOp:
    op: str  # "+" or "-"
    operand: Node


@dataclass(frozen=True, slots=True)
class BinaryOp:
    op: str  # "+", "-", "*", "/", "mod", "^"
    left: Node
    right: Node
    position: int


@dataclass(frozen=True, slots=True)
class Postfix:
    op: str  # "!", "square", "reciprocal"
    operand: Node
    position: int


@dataclass(frozen=True, slots=True)
class Call:
    name: str
    args: tuple[Node, ...]
    position: int


Node = Number | Name | UnaryOp | BinaryOp | Postfix | Call
