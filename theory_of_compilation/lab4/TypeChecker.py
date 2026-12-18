from collections import defaultdict

import AST
from SymbolTable import SymbolTable, VariableSymbol


INT = 'int'
FLOAT = 'float'
STRING = 'string'
MATRIX = 'matrix'
UNKNOWN = 'unknown'

NUMBERS = (INT, FLOAT)
ELEMENTWISE = ('+', '-', '.+', '.-', '.*', './')
DOT_OPERATORS = ('.+', '.-', '.*', './')
RELATIONAL = ('<', '>', '<=', '>=', '==', '!=')

ttype = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: UNKNOWN)))

for op in ('+', '-', '*'):
    ttype[op][INT][INT] = INT
    ttype[op][INT][FLOAT] = FLOAT
    ttype[op][FLOAT][INT] = FLOAT
    ttype[op][FLOAT][FLOAT] = FLOAT

for left in NUMBERS:
    for right in NUMBERS:
        ttype['/'][left][right] = FLOAT

ttype['+'][STRING][STRING] = STRING

for op in RELATIONAL:
    for left in NUMBERS:
        for right in NUMBERS:
            ttype[op][left][right] = INT

ttype['=='][STRING][STRING] = INT
ttype['!='][STRING][STRING] = INT


class Type(object):

    def __init__(self, kind, shape=None, elem=None):
        self.kind = kind
        self.shape = shape
        self.elem = elem

    def __str__(self):
        if self.kind != MATRIX:
            return self.kind
        dims = "x".join("?" if dim is None else str(dim) for dim in self.shape)
        name = "vector" if len(self.shape) == 1 else "matrix"
        return f"{name} {dims}"


def unknown():
    return Type(UNKNOWN)


def merge_elem(left, right):
    return FLOAT if FLOAT in (left.elem, right.elem) else INT


def shapes_match(left, right):
    if len(left) != len(right):
        return False
    return all(a is None or b is None or a == b for a, b in zip(left, right))


def merge_shapes(left, right):
    return tuple(a if a is not None else b for a, b in zip(left, right))


def as_matrix(shape):
    return shape if len(shape) == 2 else (1, shape[0])


def constant(node):
    return int(node.value) if isinstance(node, AST.IntNum) else None


class NodeVisitor(object):

    def visit(self, node):
        method = 'visit_' + node.__class__.__name__
        visitor = getattr(self, method, self.generic_visit)
        return visitor(node)

    def generic_visit(self, node):
        if isinstance(node, list):
            for elem in node:
                self.visit(elem)
        else:
            for child in vars(node).values():
                if isinstance(child, list):
                    for item in child:
                        if isinstance(item, AST.Node):
                            self.visit(item)
                elif isinstance(child, AST.Node):
                    self.visit(child)


class TypeChecker(NodeVisitor):

    def __init__(self):
        self.global_table = SymbolTable(None, 'global')
        self.table = self.global_table
        self.loop_depth = 0
        self.errors = []

    def error(self, lineno, message):
        self.errors.append((lineno, message))
        print(f"Line {lineno}: {message}")

    def declare(self, name, type):
        scope = self.table
        while scope is not None:
            if name in scope.symbols:
                scope.put(name, VariableSymbol(name, type))
                return
            scope = scope.getParentScope()
        self.global_table.put(name, VariableSymbol(name, type))

    def binary(self, op, left, right, lineno):
        if UNKNOWN in (left.kind, right.kind):
            return unknown()

        if left.kind != MATRIX and right.kind != MATRIX:
            if op in DOT_OPERATORS:
                self.error(lineno, f"element-wise operator {op} requires matrices, got {left} and {right}")
                return unknown()
            result = ttype[op][left.kind][right.kind]
            if result == UNKNOWN:
                self.error(lineno, f"unsupported operand types for {op}: {left} and {right}")
            return Type(result)

        if left.kind == MATRIX and right.kind == MATRIX:
            if op in ELEMENTWISE:
                if not shapes_match(left.shape, right.shape):
                    self.error(lineno, f"incompatible dimensions for {op}: {left} and {right}")
                    return unknown()
                return Type(MATRIX, merge_shapes(left.shape, right.shape), merge_elem(left, right))
            if op == '*':
                rows, inner_left = as_matrix(left.shape)
                inner_right, cols = as_matrix(right.shape)
                if inner_left is not None and inner_right is not None and inner_left != inner_right:
                    self.error(lineno, f"incompatible dimensions for matrix multiplication: {left} and {right}")
                    return unknown()
                return Type(MATRIX, (rows, cols), merge_elem(left, right))
            self.error(lineno, f"unsupported operand types for {op}: {left} and {right}")
            return unknown()

        scalar = right if left.kind == MATRIX else left
        matrix = left if left.kind == MATRIX else right
        if scalar.kind in NUMBERS and (op == '*' or (op == '/' and left.kind == MATRIX)):
            return Type(MATRIX, matrix.shape, FLOAT if FLOAT in (scalar.kind, matrix.elem) else matrix.elem)
        self.error(lineno, f"cannot apply {op} to {left} and {right}")
        return unknown()

    def check_index(self, node, dim, name):
        type = self.visit(node)
        if type.kind not in (INT, UNKNOWN):
            self.error(node.lineno, f"index of {name} must be integer, got {type}")
            return
        value = constant(node)
        if value is not None and dim is not None and not 0 <= value < dim:
            self.error(node.lineno, f"index {value} out of range for {name} with size {dim}")

    def visit_Instructions(self, node):
        for instruction in node.instructions:
            self.visit(instruction)

    def visit_IntNum(self, node):
        return Type(INT)

    def visit_FloatNum(self, node):
        return Type(FLOAT)

    def visit_String(self, node):
        return Type(STRING)

    def visit_Variable(self, node):
        symbol = self.table.get(node.name)
        if symbol is None:
            self.error(node.lineno, f"undefined variable {node.name}")
            return unknown()
        return symbol.type

    def visit_BinExpr(self, node):
        type1 = self.visit(node.left)
        type2 = self.visit(node.right)
        return self.binary(node.op, type1, type2, node.lineno)

    def visit_RelExpr(self, node):
        type1 = self.visit(node.left)
        type2 = self.visit(node.right)
        if UNKNOWN in (type1.kind, type2.kind):
            return Type(INT)
        if ttype[node.op][type1.kind][type2.kind] == UNKNOWN:
            self.error(node.lineno, f"comparison {node.op} requires scalars, got {type1} and {type2}")
        return Type(INT)

    def visit_UnaryMinus(self, node):
        type = self.visit(node.expr)
        if type.kind == STRING:
            self.error(node.lineno, f"unary minus not allowed for {type}")
            return unknown()
        return type

    def visit_Transpose(self, node):
        type = self.visit(node.expr)
        if type.kind == STRING:
            self.error(node.lineno, f"transpose not allowed for {type}")
            return unknown()
        if type.kind != MATRIX:
            return type
        shape = (type.shape[0], 1) if len(type.shape) == 1 else (type.shape[1], type.shape[0])
        return Type(MATRIX, shape, type.elem)

    def visit_Vector(self, node):
        types = [self.visit(element) for element in node.elements]
        if any(type.kind == UNKNOWN for type in types):
            return unknown()

        if all(type.kind in NUMBERS for type in types):
            elem = FLOAT if any(type.kind == FLOAT for type in types) else INT
            return Type(MATRIX, (len(types),), elem)

        if all(type.kind == MATRIX and len(type.shape) == 1 for type in types):
            sizes = [type.shape[0] for type in types]
            known = {size for size in sizes if size is not None}
            if len(known) > 1:
                listed = ", ".join("?" if size is None else str(size) for size in sizes)
                self.error(node.lineno, f"matrix initialized with vectors of different sizes: {listed}")
                return unknown()
            elem = FLOAT if any(type.elem == FLOAT for type in types) else INT
            return Type(MATRIX, (len(types), known.pop() if known else None), elem)

        self.error(node.lineno, "matrix elements must be all numbers or all vectors")
        return unknown()

    def visit_Function(self, node):
        types = [self.visit(arg) for arg in node.args]
        if len(node.args) not in (1, 2):
            self.error(node.lineno, f"{node.name} takes 1 or 2 arguments, got {len(node.args)}")
            return unknown()

        dims = []
        valid = True
        for arg, type in zip(node.args, types):
            if type.kind == UNKNOWN:
                dims.append(None)
                continue
            if type.kind != INT:
                self.error(node.lineno, f"{node.name} argument must be integer, got {type}")
                valid = False
                continue
            value = constant(arg)
            if value is not None and value <= 0:
                self.error(node.lineno, f"{node.name} argument must be positive, got {value}")
                valid = False
                continue
            dims.append(value)

        if not valid:
            return unknown()
        if len(dims) == 1:
            dims = dims * 2
        return Type(MATRIX, tuple(dims), FLOAT)

    def visit_Ref(self, node):
        name = node.variable.name
        type = self.visit(node.variable)

        if type.kind == UNKNOWN:
            for index in node.indexes:
                self.generic_visit(index) if isinstance(index, AST.Range) else self.visit(index)
            return unknown()

        if type.kind != MATRIX:
            self.error(node.lineno, f"{name} is {type} and cannot be indexed")
            return unknown()

        if len(node.indexes) != len(type.shape):
            self.error(node.lineno, f"{name} is {type}, expected {len(type.shape)} index(es), got {len(node.indexes)}")
            return unknown()

        shape = []
        for index, dim in zip(node.indexes, type.shape):
            if isinstance(index, AST.Range):
                self.check_index(index.start, dim, name)
                self.check_index(index.end, dim, name)
                start, end = constant(index.start), constant(index.end)
                shape.append(end - start + 1 if start is not None and end is not None else None)
            else:
                self.check_index(index, dim, name)

        if not shape:
            return Type(type.elem or FLOAT)
        return Type(MATRIX, tuple(shape), type.elem)

    def visit_Range(self, node):
        for bound in (node.start, node.end):
            type = self.visit(bound)
            if type.kind not in (INT, UNKNOWN):
                self.error(node.lineno, f"range bounds must be integers, got {type}")

    def visit_Assign(self, node):
        value = self.visit(node.value)
        target = node.target

        if isinstance(target, AST.Variable):
            if node.op == '=':
                self.declare(target.name, value)
                return
            symbol = self.table.get(target.name)
            if symbol is None:
                self.error(node.lineno, f"undefined variable {target.name}")
                return
            self.declare(target.name, self.binary(node.op[0], symbol.type, value, node.lineno))
            return

        element = self.visit(target)
        if node.op != '=':
            self.binary(node.op[0], element, value, node.lineno)
        elif element.kind in NUMBERS and value.kind == MATRIX:
            self.error(node.lineno, f"cannot assign {value} to single element of {target.variable.name}")

    def visit_If(self, node):
        self.check_condition(node.condition)
        self.visit(node.then)
        if node.else_ is not None:
            self.visit(node.else_)

    def visit_While(self, node):
        self.check_condition(node.condition)
        self.loop_depth += 1
        self.visit(node.body)
        self.loop_depth -= 1

    def visit_For(self, node):
        self.visit(node.range)
        self.table = self.table.pushScope('for')
        self.table.put(node.variable.name, VariableSymbol(node.variable.name, Type(INT)))
        self.loop_depth += 1
        self.visit(node.body)
        self.loop_depth -= 1
        self.table = self.table.popScope()

    def check_condition(self, node):
        type = self.visit(node)
        if type.kind not in (INT, FLOAT, UNKNOWN):
            self.error(node.lineno, f"condition must be scalar, got {type}")

    def visit_Break(self, node):
        if self.loop_depth == 0:
            self.error(node.lineno, "break outside loop")

    def visit_Continue(self, node):
        if self.loop_depth == 0:
            self.error(node.lineno, "continue outside loop")

    def visit_Return(self, node):
        if node.value is not None:
            self.visit(node.value)

    def visit_Print(self, node):
        for value in node.values:
            self.visit(value)

    def visit_Error(self, node):
        return unknown()
