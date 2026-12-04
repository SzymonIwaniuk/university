import AST


def addToClass(cls):

    def decorator(func):
        setattr(cls, func.__name__, func)
        return func
    return decorator


def line(indent, text):
    print("|  " * indent + str(text))


class TreePrinter:

    @addToClass(AST.Node)
    def printTree(self, indent=0):
        raise Exception("printTree not defined in class " + self.__class__.__name__)

    @addToClass(AST.IntNum)
    def printTree(self, indent=0):
        line(indent, self.value)

    @addToClass(AST.FloatNum)
    def printTree(self, indent=0):
        line(indent, self.value)

    @addToClass(AST.String)
    def printTree(self, indent=0):
        line(indent, self.value)

    @addToClass(AST.Variable)
    def printTree(self, indent=0):
        line(indent, self.name)

    @addToClass(AST.BinExpr)
    def printTree(self, indent=0):
        line(indent, self.op)
        self.left.printTree(indent + 1)
        self.right.printTree(indent + 1)

    @addToClass(AST.RelExpr)
    def printTree(self, indent=0):
        line(indent, self.op)
        self.left.printTree(indent + 1)
        self.right.printTree(indent + 1)

    @addToClass(AST.UnaryMinus)
    def printTree(self, indent=0):
        line(indent, "-")
        self.expr.printTree(indent + 1)

    @addToClass(AST.Transpose)
    def printTree(self, indent=0):
        line(indent, "TRANSPOSE")
        self.expr.printTree(indent + 1)

    @addToClass(AST.Vector)
    def printTree(self, indent=0):
        line(indent, "VECTOR")
        for element in self.elements:
            element.printTree(indent + 1)

    @addToClass(AST.Function)
    def printTree(self, indent=0):
        line(indent, self.name)
        for arg in self.args:
            arg.printTree(indent + 1)

    @addToClass(AST.Ref)
    def printTree(self, indent=0):
        line(indent, "REF")
        self.variable.printTree(indent + 1)
        for index in self.indexes:
            index.printTree(indent + 1)

    @addToClass(AST.Range)
    def printTree(self, indent=0):
        line(indent, "RANGE")
        self.start.printTree(indent + 1)
        self.end.printTree(indent + 1)

    @addToClass(AST.Assign)
    def printTree(self, indent=0):
        line(indent, self.op)
        self.target.printTree(indent + 1)
        self.value.printTree(indent + 1)

    @addToClass(AST.If)
    def printTree(self, indent=0):
        line(indent, "IF")
        self.condition.printTree(indent + 1)
        line(indent, "THEN")
        self.then.printTree(indent + 1)
        if self.else_ is not None:
            line(indent, "ELSE")
            self.else_.printTree(indent + 1)

    @addToClass(AST.While)
    def printTree(self, indent=0):
        line(indent, "WHILE")
        self.condition.printTree(indent + 1)
        self.body.printTree(indent + 1)

    @addToClass(AST.For)
    def printTree(self, indent=0):
        line(indent, "FOR")
        self.variable.printTree(indent + 1)
        self.range.printTree(indent + 1)
        self.body.printTree(indent + 1)

    @addToClass(AST.Break)
    def printTree(self, indent=0):
        line(indent, "BREAK")

    @addToClass(AST.Continue)
    def printTree(self, indent=0):
        line(indent, "CONTINUE")

    @addToClass(AST.Return)
    def printTree(self, indent=0):
        line(indent, "RETURN")
        if self.value is not None:
            self.value.printTree(indent + 1)

    @addToClass(AST.Print)
    def printTree(self, indent=0):
        line(indent, "PRINT")
        for value in self.values:
            value.printTree(indent + 1)

    @addToClass(AST.Instructions)
    def printTree(self, indent=0):
        for instruction in self.instructions:
            instruction.printTree(indent)

    @addToClass(AST.Error)
    def printTree(self, indent=0):
        line(indent, "ERROR")
