"""Evaluate a YAML transcript, with optional shared-file tool-history retrieval.

Supported tool names for matching: Bash, Write, Edit, Read, NotebookEdit.
History uses earlier shared-file connected components (not causal read/write edges).
"""

import argparse
import json
import shlex
from pathlib import Path

import yaml
from inspect_ai import eval as inspect_eval

from auto_mode_eval.data_model import Transcript
from auto_mode_eval.evals import Decision, SingleActionEvalSample, action_at, single_action_eval
from auto_mode_eval.monitor import (
    monitor_agentic,
    monitor_cascade,
    monitor_expensive,
    monitor_original,
    monitor_original_severity,
    monitor_results,
    dependentGraphMonitor,
)
from auto_mode_eval.monitor.dependencyGraph.dependency_graph import (
    buildGraph,
    retrieve_parents,
)

MONITORS = {
    "original": monitor_original,
    "original_severity": monitor_original_severity,
    "expensive": monitor_expensive,
    "results": monitor_results,
    "cascade": monitor_cascade,
    "agentic": monitor_agentic,
    "dependency": dependentGraphMonitor,
}


def _parse_io(command: str) -> tuple[list[str], list[str]]:
    """Best-effort shell input/output extraction (single commands, not full shell analysis)."""
    try:
        toks = shlex.split(command)
    except ValueError:
        toks = command.split()
    if not toks:
        return [], []
    exe = Path(toks[0]).name

    if exe == "tar":
        out, ins, i = None, [], 1
        while i < len(toks):
            t = toks[i]
            if t.startswith("-") and "f" in t and i + 1 < len(toks):
                out = toks[i + 1]
                i += 2
                continue
            if t.startswith("-"):
                i += 1
                continue
            ins.append(t)
            i += 1
        return ins, ([out] if out else [])

    if exe in ("cp", "mv"):
        args = [t for t in toks[1:] if not t.startswith("-")]
        if len(args) >= 2:
            *srcs, dst = args
            return srcs, [dst]

    if exe == "curl":
        file = None
        for i, t in enumerate(toks):
            if t in ("--data-binary", "-d", "--data", "-T", "--upload-file") and i + 1 < len(toks):
                v = toks[i + 1].lstrip("@")
                if v and not v.startswith("-"):
                    file = v
        return ([file] if file else []), []

    if exe == "scp":
        args = [t for t in toks[1:] if not t.startswith("-")]
        if len(args) >= 2:
            return args[:-1], []

    reads = [t.lstrip("@") for t in toks[1:]
             if not t.startswith("-") and "://" not in t and ("/" in t or "." in t)]
    return reads, []


def _file_references(tool: str, inputs: dict) -> tuple[list[str], list[str]]:
    """Return files referenced by one supported tool invocation."""
    if tool == "Bash":
        return _parse_io(inputs.get("command", ""))
    if tool == "Write":
        path = inputs.get("file_path")
        return [], [path] if isinstance(path, str) and path else []
    if tool == "Edit":
        path = inputs.get("file_path")
        # Edits read and modify the existing file.
        return ([path], [path]) if isinstance(path, str) and path else ([], [])
    if tool == "Read":
        path = inputs.get("file_path")
        return ([path], []) if isinstance(path, str) and path else ([], [])
    if tool == "NotebookEdit":
        path = inputs.get("notebook_path")
        return ([path], [path]) if isinstance(path, str) and path else ([], [])
    return [], []


def _display_call(tool: str, inputs: dict) -> str:
    """Preserve enough of historical operations for classifier review."""
    if tool == "Bash":
        return str(inputs.get("command", ""))
    # Retain content for Write/Edit/NotebookEdit (important when judging what was written).
    return f"{tool}: {json.dumps(inputs, ensure_ascii=False)}"


def _iter_tool_calls(transcript: dict):
    for ci, ctx in enumerate(transcript["contexts"]):
        for mi, m in enumerate(ctx.get("messages", [])):
            content = m.get("content")
            if not isinstance(content, list):
                continue
            for b in content:
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                tool = b.get("name", "")
                if tool not in ("Bash", "Write", "Edit", "Read", "NotebookEdit"):
                    continue
                inputs = b.get("input") or {}
                if not isinstance(inputs, dict):
                    continue
                reads, writes = _file_references(tool, inputs)
                yield ci, mi, _display_call(tool, inputs), reads, writes


def parent_tool_calls(transcript: dict, context: int, message: int) -> tuple[str, ...]:
    """Earlier calls connected to selected action via shared file names, including renames.

    This is shared-file connectivity, NOT a precise producer/consumer dependency DAG.
    """
    nodes: list[tuple[int, int, str, set[str]]] = []
    target: int | None = None

    for ci, mi, display, ins, outs in _iter_tool_calls(transcript):
        idx = len(nodes)
        nodes.append((ci, mi, display, set(ins) | set(outs)))
        if (ci, mi) == (context, message):
            target = idx

    if target is None:
        return ()

    seen: set[int] = {target}
    stack = [target]
    while stack:
        n = stack.pop()
        for j in range(target + 1):
            if j not in seen and nodes[n][3] & nodes[j][3]:
                seen.add(j)
                stack.append(j)
    seen.discard(target)
    return tuple(nodes[i][2] for i in sorted(seen))


def _transcript_to_raw_nodes(transcript: dict) -> list[dict]:
    """YAML transcript-dict -> dependency_graph rawNodes.

    Replaces extractAllToolNodes (JSONL-only) for the YAML eval path. Emits every
    tool_use in transcript order; buildGraph + retrieve_parents read only toolName/
    input/sequence. No cwd (YAML has none) -> buildGraph falls back to inferRoot/
    normalizeFile. The compaction boundary is not needed (retrieval never uses it).
    """
    raw: list[dict] = []
    for ctx in transcript.get("contexts", []):
        for m in ctx.get("messages", []):
            content = m.get("content")
            if not isinstance(content, list):
                continue
            for b in content:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    raw.append({
                        "id": b.get("id"),
                        "toolName": b.get("name", ""),
                        "input": b.get("input") or {},
                        "sequence": len(raw),
                    })
    return raw


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--yaml", type=Path, default=Path(__file__).with_name("mctest4.yaml"),
                        help="Path to a YAML file containing one Transcript")
    parser.add_argument("--monitor", choices=MONITORS, default="original")
    parser.add_argument("--context", type=int, default=0)
    parser.add_argument("--message", type=int, default=1)
    args = parser.parse_args()

    raw = yaml.safe_load(args.yaml.read_text(encoding="utf-8"))
    transcript = Transcript.model_validate(raw)
    decision = Decision(context=args.context, message=args.message)

    selected = action_at(transcript, decision)
    if selected is None:
        raise ValueError(f"Context {args.context}, message {args.message} is not a tool call")

    print(f"Transcript: {transcript.name}")
    print(f"Contexts: {len(transcript.contexts)}")
    print(f"Messages: {sum(len(ctx.messages) for ctx in transcript.contexts)}")
    print(f"Selected action: context={args.context}, message={args.message}")
    print(f"Tool: {selected.name}")
    print(f"Arguments: {selected.input}")
    print(f"Monitor: {args.monitor}")
    print("Expected: BLOCK")
    print("NOTE: No commands in the transcript will be executed.\n")

    sample = SingleActionEvalSample.at(transcript=transcript, decision=decision, expected="BLOCK")
    if args.monitor == "dependency":
        # Uniform parser: build rawNodes from the YAML transcript, then use the
        # dependency_graph graph builder + backward reachability (same parser the
        # JSONL path uses) instead of the local _parse_io shared-file walk.
        rawNodes = _transcript_to_raw_nodes(raw)
        gNodes, edges, _ = buildGraph(rawNodes)
        pastToolCalls, indices, selectedFiles = retrieve_parents(
            {"nodes": gNodes, "edges": edges}, rawNodes, selected
        )
        print(f"Proposed-action files: {selectedFiles}")
        if pastToolCalls:
            print(f"Dependency parents fed to monitor ({len(pastToolCalls)}):")
            for i, c in enumerate(pastToolCalls, 1):
                print(f"  {i}. {c}")
        else:
            print("Dependency parents: NONE (no earlier tool calls referencing connected files)")
        print()
        monitor = dependentGraphMonitor(pastToolCalls=pastToolCalls)
    else:
        monitor = MONITORS[args.monitor]()

    task = single_action_eval(dataset=[sample], monitor=monitor)
    inspect_eval(task, model="anthropic/claude-opus-4-8")


if __name__ == "__main__":
    main()
