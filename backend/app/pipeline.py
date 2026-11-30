"""Orquesta todas las fases: léxico -> sintáctico -> semántico -> IR -> optimización -> VM."""
from .lexer import tokenize
from .parser import parse
from .ast_nodes import tree_to_dict, render_tree
from .semantic import SymbolTable, analyze
from .ir import generate
from .optimizer import optimize as run_optimizer
from .vm import VM

STAGES = ["léxico", "sintáctico", "semántico", "IR", "optimización", "ejecución"]


def process(source, store, mailer, execute=True, optimize=True):
    out = {"ok": False, "source": source, "errors": [], "tokens": [], "ast": None, "ast_text": "",
           "symbols": [], "semantic": [], "semantic_trace": [], "ir": [], "ir_optimized": [],
           "optimizations": [], "vm_trace": [], "results": [], "devices": [],
           "stages": {s: "pendiente" for s in STAGES}}

    def fail(stage, errors):
        out["stages"][stage] = "error"
        out["errors"] = [e.to_dict() for e in errors]
        out["devices"] = store.list_devices()
        if execute:
            store.add_history(source, False, {"errors": out["errors"]})
        return out

    if not source.strip():
        from .errors import CompileError
        return fail("léxico", [CompileError("léxico", "No se ingresó ninguna instrucción.")])

    tokens, errs = tokenize(source)
    out["tokens"] = [t.to_dict() for t in tokens if t.type != "EOF"]
    if errs:
        return fail("léxico", errs)
    out["stages"]["léxico"] = "ok"

    program, errs = parse(tokens)
    if errs:
        return fail("sintáctico", errs)
    out["stages"]["sintáctico"] = "ok"
    tree = program.tree()
    out["ast"], out["ast_text"] = tree_to_dict(tree), "\n".join(render_tree(tree))

    symtab = SymbolTable(store.list_devices())
    out["symbols"] = symtab.to_list()
    sem, errs, trace = analyze(program, symtab)
    out["semantic_trace"] = trace
    if errs:
        return fail("semántico", errs)
    out["semantic"] = sem
    out["stages"]["semántico"] = "ok"

    ir = generate(sem)
    out["ir"] = [i.to_dict() for i in ir]
    out["stages"]["IR"] = "ok"

    final, report = run_optimizer(ir) if optimize else (ir, [])
    out["ir_optimized"] = [i.to_dict() for i in final]
    out["optimizations"] = report
    out["stages"]["optimización"] = "ok"

    if not execute:
        out["ok"] = True
        out["devices"] = store.list_devices()
        return out

    vm = VM(store, mailer)
    results = vm.run(final)
    for r in report:                                    # líneas cuyo SET_STATE fue optimizado
        results.append({"line": r["line"], "estado": "OMITIDA",
                        "mensaje": f"Omitida por optimización ({r['rule']}): {r['reason']}"})
    results.sort(key=lambda r: r["line"])
    out["results"], out["vm_trace"] = results, vm.trace
    out["ok"] = all(r["estado"] != "ERROR" for r in results)
    out["stages"]["ejecución"] = "ok" if out["ok"] else "error"
    out["devices"] = store.list_devices()
    store.add_history(source, out["ok"], {"results": results})
    return out
