import ast
import operator
import re
from decimal import Decimal, DecimalException

from ..config import Problem

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def compute(node, expression):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return Decimal(ast.get_source_segment(expression, node))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = compute(node.operand, expression)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left = compute(node.left, expression)
        right = compute(node.right, expression)
        if isinstance(node.op, ast.Div) and not right:
            raise Problem("除数不能为零")
        return OPS[type(node.op)](left, right)
    raise Problem("仅支持基础四则运算")


async def run(ctx, args):
    expression = args.expression.replace("×", "*").replace("÷", "/")
    if not re.fullmatch(r"[0-9.+*/() -]{1,200}", expression):
        raise Problem("表达式包含非法字符")
    try:
        answer = compute(ast.parse(expression, mode="eval").body, expression)
    except (SyntaxError, ValueError, DecimalException) as exc:
        raise Problem("无效的算术表达式") from exc
    return f"{args.expression} = {answer:f}"
