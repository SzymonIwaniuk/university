class Node(object):
    pass


class IntNum(Node):
    def __init__(self, value):
        self.value = value


class FloatNum(Node):
    def __init__(self, value):
        self.value = value


class String(Node):
    def __init__(self, value):
        self.value = value


class Variable(Node):
    def __init__(self, name):
        self.name = name


class BinExpr(Node):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right


class RelExpr(Node):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right


class UnaryMinus(Node):
    def __init__(self, expr):
        self.expr = expr


class Transpose(Node):
    def __init__(self, expr):
        self.expr = expr


class Vector(Node):
    def __init__(self, elements):
        self.elements = elements


class Function(Node):
    def __init__(self, name, args):
        self.name = name
        self.args = args


class Ref(Node):
    def __init__(self, variable, indexes):
        self.variable = variable
        self.indexes = indexes


class Range(Node):
    def __init__(self, start, end):
        self.start = start
        self.end = end


class Assign(Node):
    def __init__(self, op, target, value):
        self.op = op
        self.target = target
        self.value = value


class If(Node):
    def __init__(self, condition, then, else_=None):
        self.condition = condition
        self.then = then
        self.else_ = else_


class While(Node):
    def __init__(self, condition, body):
        self.condition = condition
        self.body = body


class For(Node):
    def __init__(self, variable, range, body):
        self.variable = variable
        self.range = range
        self.body = body


class Break(Node):
    pass


class Continue(Node):
    pass


class Return(Node):
    def __init__(self, value=None):
        self.value = value


class Print(Node):
    def __init__(self, values):
        self.values = values


class Instructions(Node):
    def __init__(self, instructions):
        self.instructions = instructions


class Error(Node):
    def __init__(self):
        pass
