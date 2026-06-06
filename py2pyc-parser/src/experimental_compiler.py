"""本文件意图：

提供 phase2 stage5 的实验性手写编译路径。

当前阶段不直接生成真实 `.pyc`，而是自己组织一份更接近字节码的结果：
- 常量池
- 名字池
- 局部变量表
- 伪指令序列

这样做的意义是：
- 项目不再只停留在“观察 AST / IR / symbols”
- 开始真正自己决定“一个语句应该编译成哪些步骤”
- 但又不会一下子把现有稳定主链路打坏
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field

from .bytecode_ir import ExperimentalCompiledScope, PseudoInstruction


def compile_experimental_module(tree: ast.AST) -> ExperimentalCompiledScope:
    """把模块 AST 编译成实验性结果。"""
    if not isinstance(tree, ast.Module):
        raise TypeError("experimental compiler currently expects ast.Module")
    builder = ScopeBuilder(name="<module>", kind="module")
    builder.compile_block(tree.body)
    builder.emit("RETURN_CONST", "None")
    return builder.build()


@dataclass(slots=True)
class ScopeBuilder:
    """负责构造单个作用域的实验性编译结果。"""

    name: str
    kind: str
    locals: list[str] = field(default_factory=list)
    constants: list[str] = field(default_factory=list)
    names: list[str] = field(default_factory=list)
    instructions: list[PseudoInstruction] = field(default_factory=list)
    children: list[ExperimentalCompiledScope] = field(default_factory=list)
    unsupported: list[str] = field(default_factory=list)
    label_counter: int = 0
    loop_stack: list["LoopContext"] = field(default_factory=list)

    def build(self) -> ExperimentalCompiledScope:
        """产出最终结果。"""
        return ExperimentalCompiledScope(
            name=self.name,
            kind=self.kind,
            constants=self.constants[:],
            names=self.names[:],
            locals=self.locals[:],
            instructions=self.instructions[:],
            children=self.children[:],
            unsupported=self.unsupported[:],
        )

    def emit(self, opcode: str, argument: str = "") -> None:
        """追加一条伪指令。"""
        self.instructions.append(PseudoInstruction(opcode=opcode, argument=argument))

    def emit_label(self, label: str) -> None:
        """追加一个标签。"""
        self.emit("LABEL", label)

    def make_label(self, prefix: str) -> str:
        """生成一个稳定的标签名。"""
        label = f"{prefix}_{self.label_counter}"
        self.label_counter += 1
        return label

    def add_name(self, name: str) -> int:
        """把名字加入名字池。"""
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)

    def add_local(self, name: str) -> int:
        """把局部变量名加入局部变量表。"""
        if name not in self.locals:
            self.locals.append(name)
        return self.locals.index(name)

    def add_constant(self, value: str) -> int:
        """把常量摘要加入常量池。"""
        if value not in self.constants:
            self.constants.append(value)
        return self.constants.index(value)

    def mark_unsupported(self, node: ast.AST, reason: str) -> None:
        """记录一个尚未支持的节点。"""
        location = f"line {getattr(node, 'lineno', '?')}"
        self.unsupported.append(f"{location}: {reason}")

    def compile_block(self, nodes: list[ast.stmt]) -> None:
        """顺序编译一个语句块。"""
        for node in nodes:
            self.compile_statement(node)

    def compile_statement(self, node: ast.stmt) -> None:
        """编译单条语句。"""
        if isinstance(node, ast.Assign):
            self.compile_assign(node)
            return

        if isinstance(node, ast.AugAssign):
            self.compile_augassign(node)
            return

        if isinstance(node, ast.Expr):
            if self.compile_expression(node.value):
                self.emit("POP_TOP")
            return

        if isinstance(node, ast.Return):
            if node.value is None:
                self.emit("RETURN_CONST", "None")
            elif self.compile_expression(node.value):
                self.emit("RETURN_VALUE")
            return

        if isinstance(node, ast.Assert):
            if self.compile_expression(node.test):
                self.emit("ASSERT_TRUE")
            return

        if isinstance(node, ast.FunctionDef):
            self.compile_function(node)
            return

        if isinstance(node, ast.If):
            self.compile_if(node)
            return

        if isinstance(node, ast.While):
            self.compile_while(node)
            return

        if isinstance(node, ast.For):
            self.compile_for(node)
            return

        if isinstance(node, ast.Break):
            self.compile_break(node)
            return

        if isinstance(node, ast.Continue):
            self.compile_continue(node)
            return

        # 类、异常、with 等更复杂结构，继续留到后面阶段。
        self.mark_unsupported(node, f"unsupported statement: {type(node).__name__}")

    def compile_function(self, node: ast.FunctionDef) -> None:
        """编译函数定义。"""
        child = ScopeBuilder(name=node.name, kind="function")
        for argument in node.args.args:
            child.add_local(argument.arg)
        child.compile_block(node.body)
        # 如果函数体里没有显式 return，补一个 None 返回。
        if not child.instructions or child.instructions[-1].opcode not in {"RETURN_VALUE", "RETURN_CONST"}:
            child.emit("RETURN_CONST", "None")

        compiled_child = child.build()
        self.children.append(compiled_child)

        const_index = self.add_constant(f"<scope {node.name}>")
        self.emit("LOAD_CONST", f"{const_index} (<scope {node.name}>)")
        self.emit("MAKE_FUNCTION")
        name_index = self.add_name(node.name)
        self.emit("STORE_NAME", f"{name_index} ({node.name})")

    def compile_assign(self, node: ast.Assign) -> None:
        """编译赋值语句。"""
        if not self.compile_expression(node.value):
            return

        for target in node.targets:
            self.compile_store_target(target)

    def compile_augassign(self, node: ast.AugAssign) -> None:
        """编译增量赋值。"""
        if not self.compile_load_target(node.target):
            return
        if not self.compile_expression(node.value):
            return

        operator_text = binop_to_text(node.op)
        if operator_text is None:
            self.mark_unsupported(node, f"unsupported augassign operator: {type(node.op).__name__}")
            return

        self.emit("BINARY_OP", operator_text)
        self.compile_store_target(node.target)

    def compile_if(self, node: ast.If) -> None:
        """编译 if / else。"""
        else_label = self.make_label("if_else")
        end_label = self.make_label("if_end")

        if not self.compile_expression(node.test):
            return
        self.emit("POP_JUMP_IF_FALSE", else_label)
        self.compile_block(node.body)
        self.emit("JUMP_FORWARD", end_label)
        self.emit_label(else_label)
        self.compile_block(node.orelse)
        self.emit_label(end_label)

    def compile_while(self, node: ast.While) -> None:
        """编译 while。"""
        start_label = self.make_label("while_start")
        end_label = self.make_label("while_end")
        else_label = self.make_label("while_else") if node.orelse else end_label

        self.loop_stack.append(LoopContext(continue_label=start_label, break_label=end_label))
        self.emit_label(start_label)
        if not self.compile_expression(node.test):
            self.loop_stack.pop()
            return
        self.emit("POP_JUMP_IF_FALSE", else_label)
        self.compile_block(node.body)
        self.emit("JUMP_BACKWARD", start_label)
        self.loop_stack.pop()
        if node.orelse:
            self.emit_label(else_label)
            self.compile_block(node.orelse)
        self.emit_label(end_label)

    def compile_for(self, node: ast.For) -> None:
        """编译 for。"""
        loop_label = self.make_label("for_loop")
        end_label = self.make_label("for_end")
        else_label = self.make_label("for_else") if node.orelse else end_label

        if not self.compile_expression(node.iter):
            return
        self.emit("GET_ITER")
        self.loop_stack.append(LoopContext(continue_label=loop_label, break_label=end_label))
        self.emit_label(loop_label)
        self.emit("FOR_ITER", else_label)
        self.compile_store_target(node.target)
        self.compile_block(node.body)
        self.emit("JUMP_BACKWARD", loop_label)
        self.loop_stack.pop()
        if node.orelse:
            self.emit_label(else_label)
            self.compile_block(node.orelse)
        self.emit_label(end_label)

    def compile_break(self, node: ast.Break) -> None:
        """编译 break。"""
        if not self.loop_stack:
            self.mark_unsupported(node, "break outside loop")
            return
        self.emit("JUMP_FORWARD", self.loop_stack[-1].break_label)

    def compile_continue(self, node: ast.Continue) -> None:
        """编译 continue。"""
        if not self.loop_stack:
            self.mark_unsupported(node, "continue outside loop")
            return
        self.emit("JUMP_BACKWARD", self.loop_stack[-1].continue_label)

    def compile_store_target(self, target: ast.AST) -> bool:
        """编译赋值目标。"""
        if isinstance(target, ast.Name):
            self.emit_store_name(target.id)
            return True

        if isinstance(target, ast.Tuple):
            self.emit("UNPACK_SEQUENCE", str(len(target.elts)))
            success = True
            for element in target.elts:
                if not self.compile_store_target(element):
                    success = False
            return success

        if isinstance(target, ast.Subscript):
            if not self.compile_expression(target.value):
                return False
            if not self.compile_expression(target.slice):
                return False
            self.emit("STORE_SUBSCR")
            return True

        self.mark_unsupported(target, f"unsupported assignment target: {type(target).__name__}")
        return False

    def compile_load_target(self, target: ast.AST) -> bool:
        """读取赋值目标当前值，供 AugAssign 使用。"""
        if isinstance(target, ast.Name):
            self.emit_load_name(target.id)
            return True
        if isinstance(target, ast.Subscript):
            if not self.compile_expression(target.value):
                return False
            if not self.compile_expression(target.slice):
                return False
            self.emit("BINARY_SUBSCR")
            return True
        self.mark_unsupported(target, f"unsupported load target: {type(target).__name__}")
        return False

    def emit_load_name(self, name: str) -> None:
        """根据作用域类型发出合适的读取指令。"""
        if self.kind == "function" and name in self.locals:
            local_index = self.add_local(name)
            self.emit("LOAD_FAST", f"{local_index} ({name})")
            return
        name_index = self.add_name(name)
        self.emit("LOAD_NAME", f"{name_index} ({name})")

    def emit_store_name(self, name: str) -> None:
        """根据作用域类型发出合适的写入指令。"""
        if self.kind == "function":
            local_index = self.add_local(name)
            self.emit("STORE_FAST", f"{local_index} ({name})")
            return
        name_index = self.add_name(name)
        self.emit("STORE_NAME", f"{name_index} ({name})")

    def compile_expression(self, node: ast.AST) -> bool:
        """编译表达式，成功返回 True。"""
        if isinstance(node, ast.Constant):
            const_text = summarize_constant(node.value)
            const_index = self.add_constant(const_text)
            self.emit("LOAD_CONST", f"{const_index} ({const_text})")
            return True

        if isinstance(node, ast.Name):
            self.emit_load_name(node.id)
            return True

        if isinstance(node, ast.List):
            for item in node.elts:
                if not self.compile_expression(item):
                    return False
            self.emit("BUILD_LIST", str(len(node.elts)))
            return True

        if isinstance(node, ast.Tuple):
            for item in node.elts:
                if not self.compile_expression(item):
                    return False
            self.emit("BUILD_TUPLE", str(len(node.elts)))
            return True

        if isinstance(node, ast.Set):
            for item in node.elts:
                if not self.compile_expression(item):
                    return False
            self.emit("BUILD_SET", str(len(node.elts)))
            return True

        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if key is None:
                    self.mark_unsupported(node, "unsupported dict unpacking")
                    return False
                if not self.compile_expression(key):
                    return False
                if not self.compile_expression(value):
                    return False
            self.emit("BUILD_MAP", str(len(node.keys)))
            return True

        if isinstance(node, ast.BinOp):
            if not self.compile_expression(node.left):
                return False
            if not self.compile_expression(node.right):
                return False
            operator_text = binop_to_text(node.op)
            if operator_text is None:
                self.mark_unsupported(node, f"unsupported binary operator: {type(node.op).__name__}")
                return False
            self.emit("BINARY_OP", operator_text)
            return True

        if isinstance(node, ast.UnaryOp):
            if not self.compile_expression(node.operand):
                return False
            operator_text = unaryop_to_text(node.op)
            if operator_text is None:
                self.mark_unsupported(node, f"unsupported unary operator: {type(node.op).__name__}")
                return False
            self.emit(operator_text)
            return True

        if isinstance(node, ast.Compare):
            if len(node.ops) != 1 or len(node.comparators) != 1:
                self.mark_unsupported(node, "chained compare is not supported in experimental compiler")
                return False
            if not self.compile_expression(node.left):
                return False
            if not self.compile_expression(node.comparators[0]):
                return False
            operator_text = compare_to_text(node.ops[0])
            if operator_text is None:
                self.mark_unsupported(node, f"unsupported compare operator: {type(node.ops[0]).__name__}")
                return False
            self.emit("COMPARE_OP", operator_text)
            return True

        if isinstance(node, ast.Call):
            if not self.compile_expression(node.func):
                return False
            for argument in node.args:
                if not self.compile_expression(argument):
                    return False
            if node.keywords:
                # 当前阶段先允许关键字参数，但只把名字摘要记录下来。
                keyword_names = []
                for keyword in node.keywords:
                    keyword_names.append(keyword.arg or "**")
                    if not self.compile_expression(keyword.value):
                        return False
                self.emit("CALL_KW", f"{len(node.args)} positional, keywords={keyword_names}")
                return True
            self.emit("CALL", str(len(node.args)))
            return True

        if isinstance(node, ast.Attribute):
            if not self.compile_expression(node.value):
                return False
            name_index = self.add_name(node.attr)
            self.emit("LOAD_ATTR", f"{name_index} ({node.attr})")
            return True

        if isinstance(node, ast.Subscript):
            if not self.compile_expression(node.value):
                return False
            if not self.compile_expression(node.slice):
                return False
            self.emit("BINARY_SUBSCR")
            return True

        if isinstance(node, ast.Slice):
            if node.lower is not None and not self.compile_expression(node.lower):
                return False
            if node.upper is not None and not self.compile_expression(node.upper):
                return False
            if node.step is not None and not self.compile_expression(node.step):
                return False
            parts = int(node.lower is not None) + int(node.upper is not None) + int(node.step is not None)
            self.emit("BUILD_SLICE", str(parts))
            return True

        if isinstance(node, ast.BoolOp):
            operator_text = boolop_to_text(node.op)
            if operator_text is None:
                self.mark_unsupported(node, f"unsupported bool operator: {type(node.op).__name__}")
                return False
            for value in node.values:
                if not self.compile_expression(value):
                    return False
            self.emit("BOOL_OP", operator_text)
            return True

        if isinstance(node, ast.ListComp):
            self.mark_unsupported(node, "list comprehension not yet supported in experimental compiler")
            return False

        if isinstance(node, ast.SetComp):
            self.mark_unsupported(node, "set comprehension not yet supported in experimental compiler")
            return False

        if isinstance(node, ast.DictComp):
            self.mark_unsupported(node, "dict comprehension not yet supported in experimental compiler")
            return False

        if isinstance(node, ast.GeneratorExp):
            self.mark_unsupported(node, "generator expression not yet supported in experimental compiler")
            return False

        if isinstance(node, ast.Lambda):
            self.mark_unsupported(node, "lambda not yet supported in experimental compiler")
            return False

        self.mark_unsupported(node, f"unsupported expression: {type(node).__name__}")
        return False


@dataclass(slots=True)
class LoopContext:
    """保存当前循环的跳转目标。"""

    continue_label: str
    break_label: str


def summarize_constant(value) -> str:
    """把常量压缩成可读摘要。"""
    if isinstance(value, str):
        return repr(value)
    if value is None:
        return "None"
    return repr(value)


def binop_to_text(node: ast.AST) -> str | None:
    """把二元运算符转成伪指令参数。"""
    mapping = {
        ast.Add: "ADD",
        ast.Sub: "SUBTRACT",
        ast.Mult: "MULTIPLY",
        ast.Div: "TRUE_DIVIDE",
        ast.FloorDiv: "FLOOR_DIVIDE",
        ast.Mod: "MODULO",
        ast.Pow: "POWER",
    }
    return mapping.get(type(node))


def unaryop_to_text(node: ast.AST) -> str | None:
    """把一元运算符转成伪指令。"""
    mapping = {
        ast.Not: "UNARY_NOT",
        ast.USub: "UNARY_NEGATIVE",
    }
    return mapping.get(type(node))


def compare_to_text(node: ast.AST) -> str | None:
    """把比较运算符转成伪指令参数。"""
    mapping = {
        ast.Eq: "==",
        ast.NotEq: "!=",
        ast.Lt: "<",
        ast.LtE: "<=",
        ast.Gt: ">",
        ast.GtE: ">=",
        ast.Is: "is",
        ast.IsNot: "is not",
        ast.In: "in",
        ast.NotIn: "not in",
    }
    return mapping.get(type(node))


def boolop_to_text(node: ast.AST) -> str | None:
    """把布尔运算符转成伪指令参数。"""
    mapping = {
        ast.And: "AND",
        ast.Or: "OR",
    }
    return mapping.get(type(node))
