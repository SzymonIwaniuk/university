from dataclasses import dataclass, field


@dataclass
class Node:
    lineno: int = field(default=None, kw_only=True)


@dataclass
class IntNum(Node):
    value: str


@dataclass
class FloatNum(Node):
    value: str


@dataclass
class String(Node):
    value: str


@dataclass
class Variable(Node):
    name: str


@dataclass
class BinExpr(Node):
    op: str
    left: Node
    right: Node


@dataclass
class RelExpr(Node):
    op: str
    left: Node
    right: Node


@dataclass
class UnaryMinus(Node):
    expr: Node


@dataclass
class Transpose(Node):
    expr: Node


@dataclass
class Vector(Node):
    elements: list


@dataclass
class Function(Node):
    name: str
    args: list


@dataclass
class Ref(Node):
    variable: Variable
    indexes: list


@dataclass
class Range(Node):
    start: Node
    end: Node


@dataclass
class Assign(Node):
    op: str
    target: Node
    value: Node


@dataclass
class If(Node):
    condition: Node
    then: Node
    else_: Node = None


@dataclass
class While(Node):
    condition: Node
    body: Node


@dataclass
class For(Node):
    variable: Variable
    range: Range
    body: Node


@dataclass
class Break(Node):
    pass


@dataclass
class Continue(Node):
    pass


@dataclass
class Return(Node):
    value: Node = None


@dataclass
class Print(Node):
    values: list


@dataclass
class Instructions(Node):
    instructions: list


@dataclass
class Error(Node):
    pass
