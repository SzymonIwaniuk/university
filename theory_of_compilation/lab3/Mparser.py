from sly import Parser
from scanner import Scanner
import AST


class Mparser(Parser):

    tokens = Scanner.tokens

    precedence = (
        ("nonassoc", 'IFX'),
        ("nonassoc", 'ELSE'),
        ("nonassoc", '<', '>', 'LE', 'GE', 'EQ', 'NEQ'),
        ("left", '+', '-', 'DOTADD', 'DOTSUB'),
        ("left", '*', '/', 'DOTMUL', 'DOTDIV'),
        ("right", 'UMINUS'),
        ("left", "'"),
    )

    def __init__(self):
        self.errors = False

    @_('instructions_opt')
    def program(self, p):
        return AST.Instructions(p.instructions_opt)

    @_('instructions')
    def instructions_opt(self, p):
        return p.instructions

    @_('')
    def instructions_opt(self, p):
        return []

    @_('instructions instruction')
    def instructions(self, p):
        return p.instructions + [p.instruction]

    @_('instruction')
    def instructions(self, p):
        return [p.instruction]

    @_('"{" instructions "}"')
    def instruction(self, p):
        return AST.Instructions(p.instructions)

    @_('IF "(" expr ")" instruction %prec IFX')
    def instruction(self, p):
        return AST.If(p.expr, p.instruction)

    @_('IF "(" expr ")" instruction ELSE instruction')
    def instruction(self, p):
        return AST.If(p.expr, p.instruction0, p.instruction1)

    @_('WHILE "(" expr ")" instruction')
    def instruction(self, p):
        return AST.While(p.expr, p.instruction)

    @_('FOR ID "=" range instruction')
    def instruction(self, p):
        return AST.For(AST.Variable(p.ID), p.range, p.instruction)

    @_('expr ":" expr')
    def range(self, p):
        return AST.Range(p.expr0, p.expr1)

    @_('BREAK ";"')
    def instruction(self, p):
        return AST.Break()

    @_('CONTINUE ";"')
    def instruction(self, p):
        return AST.Continue()

    @_('RETURN ";"')
    def instruction(self, p):
        return AST.Return()

    @_('RETURN expr ";"')
    def instruction(self, p):
        return AST.Return(p.expr)

    @_('PRINT expr_list ";"')
    def instruction(self, p):
        return AST.Print(p.expr_list)

    @_('lvalue assign_op expr ";"')
    def instruction(self, p):
        return AST.Assign(p.assign_op, p.lvalue, p.expr)

    @_('"="', 'ADDASSIGN', 'SUBASSIGN', 'MULASSIGN', 'DIVASSIGN')
    def assign_op(self, p):
        return p[0]

    @_('ID')
    def lvalue(self, p):
        return AST.Variable(p.ID)

    @_('ID "[" subscripts "]"')
    def lvalue(self, p):
        return AST.Ref(AST.Variable(p.ID), p.subscripts)

    @_('subscripts "," subscript')
    def subscripts(self, p):
        return p.subscripts + [p.subscript]

    @_('subscript')
    def subscripts(self, p):
        return [p.subscript]

    @_('expr')
    def subscript(self, p):
        return p.expr

    @_('expr ":" expr')
    def subscript(self, p):
        return AST.Range(p.expr0, p.expr1)

    @_('expr "+" expr',
       'expr "-" expr',
       'expr "*" expr',
       'expr "/" expr',
       'expr DOTADD expr',
       'expr DOTSUB expr',
       'expr DOTMUL expr',
       'expr DOTDIV expr')
    def expr(self, p):
        return AST.BinExpr(p[1], p.expr0, p.expr1)

    @_('expr "<" expr',
       'expr ">" expr',
       'expr LE expr',
       'expr GE expr',
       'expr EQ expr',
       'expr NEQ expr')
    def expr(self, p):
        return AST.RelExpr(p[1], p.expr0, p.expr1)

    @_('"-" expr %prec UMINUS')
    def expr(self, p):
        return AST.UnaryMinus(p.expr)

    @_('expr "\'"')
    def expr(self, p):
        return AST.Transpose(p.expr)

    @_('"(" expr ")"')
    def expr(self, p):
        return p.expr

    @_('EYE "(" expr_list ")"',
       'ZEROS "(" expr_list ")"',
       'ONES "(" expr_list ")"')
    def expr(self, p):
        return AST.Function(p[0], p.expr_list)

    @_('"[" rows "]"')
    def expr(self, p):
        if len(p.rows) == 1:
            return AST.Vector(p.rows[0])
        return AST.Vector([AST.Vector(row) for row in p.rows])

    @_('rows ";" expr_list')
    def rows(self, p):
        return p.rows + [p.expr_list]

    @_('expr_list')
    def rows(self, p):
        return [p.expr_list]

    @_('ID')
    def expr(self, p):
        return AST.Variable(p.ID)

    @_('ID "[" subscripts "]"')
    def expr(self, p):
        return AST.Ref(AST.Variable(p.ID), p.subscripts)

    @_('INTNUM')
    def expr(self, p):
        return AST.IntNum(p.INTNUM)

    @_('FLOATNUM')
    def expr(self, p):
        return AST.FloatNum(p.FLOATNUM)

    @_('STRING')
    def expr(self, p):
        return AST.String(p.STRING)

    @_('expr_list "," expr')
    def expr_list(self, p):
        return p.expr_list + [p.expr]

    @_('expr')
    def expr_list(self, p):
        return [p.expr]

    @_('"(" error ")"')
    def expr(self, p):
        return AST.Error()

    @_('IF "(" error ")" instruction %prec IFX',
       'IF "(" error ")" instruction ELSE instruction',
       'WHILE "(" error ")" instruction',
       'error ";"')
    def instruction(self, p):
        return AST.Error()

    def error(self, p):
        self.errors = True
        if p:
            print(f"Syntax error at line {p.lineno}: unexpected {p.type}('{p.value}')")
        else:
            print("Syntax error: unexpected end of input")
