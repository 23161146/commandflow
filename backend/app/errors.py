"""Error común a todas las fases del compilador."""
from dataclasses import dataclass


@dataclass
class CompileError:
    phase: str      # léxico | sintáctico | semántico
    message: str
    line: int = 0
    col: int = 0

    def to_dict(self):
        return {"phase": self.phase, "message": self.message,
                "line": self.line, "col": self.col}

    def __str__(self):
        loc = f" (línea {self.line}, col {self.col})" if self.line else ""
        return f"Error {self.phase}{loc}: {self.message}"
