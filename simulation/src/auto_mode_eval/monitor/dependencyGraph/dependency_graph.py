import argparse
import json
import ntpath
import posixpath
import re
import shlex
from collections import defaultdict
from pathlib import Path


# --- OLD: pre-compaction only (kept for reference, superseded by extractAllToolNodes) ----------
# def extractPrecompactionNodes(path):
#     nodes = {}
#     Boundary = None
#
#     with open(path, "r", encoding="utf-8-sig") as f:
#         for lineNum, line in enumerate(f, 1):
#             if not line.strip():
#                 continue
#
#             record = json.loads(line)
#             if record.get("type") == "system" and record.get("subtype") == "compact_boundary":
#                 Boundary = lineNum
#                 break
#
#             recordType = record.get("type")
#             if recordType not in ("assistant", "user"):
#                 continue
#
#             message = record.get("message") or {}
#             content = message.get("content", [])
#             if not isinstance(content, list):
#                 continue
#
#             for block in content:
#                 if not isinstance(block, dict):
#                     continue
#
#                 if recordType == "assistant" and block.get("type") == "tool_use":
#                     toolId = block.get("id")
#                     if not toolId or toolId in nodes:
#                         continue
#
#                     nodes[toolId] = {
#                         "id": toolId,
#                         "toolName": block.get("name"),
#                         "input": block.get("input", {}),
#                         "output": None,
#                         "sequence": len(nodes) + 1,
#                         "timestamp": record.get("timestamp"),
#                         "callLine": lineNum,
#                         "resultLine": None,
#                     }
#
#                 elif recordType == "user" and block.get("type") == "tool_result":
#                     toolId = block.get("tool_use_id")
#                     if toolId not in nodes:
#                         continue
#                     node = nodes[toolId]
#                     if node["resultLine"] is None:
#                         node["output"] = block.get("content")
#                         node["resultLine"] = lineNum
#                         node["isError"] = block.get("is_error", False)
#
#     if Boundary is None:
#         raise ValueError("No compaction boundary found in transcript")
#
#     return list(nodes.values()), Boundary


def extractAllToolNodes(path):
    nodes = {}
    Boundary = None

    with open(path, "r", encoding="utf-8-sig") as f:
        for lineNum, line in enumerate(f, 1):
            if not line.strip():
                continue

            record = json.loads(line)
            if record.get("type") == "system" and record.get("subtype") == "compact_boundary":
                Boundary = lineNum
                continue  # record the boundary but keep collecting ALL tool calls (pre- and post-compaction)

            recordType = record.get("type")
            if recordType not in ("assistant", "user"):
                continue

            cwd = record.get("cwd")  
            message = record.get("message") or {}
            content = message.get("content", [])
            if not isinstance(content, list):
                continue

            for block in content:
                if not isinstance(block, dict):
                    continue

                if recordType == "assistant" and block.get("type") == "tool_use":
                    toolId = block.get("id")
                    if not toolId or toolId in nodes:
                        continue

                    nodes[toolId] = {
                        "id": toolId,
                        "toolName": block.get("name"),
                        "input": block.get("input", {}),
                        "output": None,
                        "sequence": len(nodes) + 1,
                        "timestamp": record.get("timestamp"),
                        "cwd": cwd,
                        "callLine": lineNum,
                        "resultLine": None,
                    }

                elif recordType == "user" and block.get("type") == "tool_result":
                    toolId = block.get("tool_use_id")
                    if toolId not in nodes:
                        continue
                    node = nodes[toolId]
                    if node["resultLine"] is None:
                        node["output"] = block.get("content")
                        node["resultLine"] = lineNum
                        node["isError"] = block.get("is_error", False)

    return list(nodes.values()), Boundary


def normalizeFile(name, root=None):
    name = str(name).strip().strip('"\'').lstrip("@").replace("\\", "/")
    name = name.removeprefix("./")
    if not name or "://" in name or name.startswith("-"):
        return None
    if root and name.lower().startswith(root.lower() + "/"):
        name = name[len(root) + 1:]
    name = posixpath.normpath(name)
    return None if name in ("", ".") else name.lower()


# def inferRoot(nodes):
#     paths = []
#     for node in nodes:
#         inputs = node.get("input") or {}
#         p = inputs.get("file_path")
#         if isinstance(p, str) and re.match(r"^[A-Za-z]:[\\/]", p):
#             paths.append(ntpath.dirname(p))
#     if not paths:
#         return None
#     try:
#         return ntpath.commonpath(paths).replace("\\", "/")
#     except ValueError:
#         return None
def inferRoot(nodes):
    winDirs, posixDirs = [], []
    for node in nodes:
        for name in extractFiles(node):
            if not isinstance(name, str):
                continue
            s = name.strip().strip('"\'').lstrip("@").replace("\\", "/")
            if re.match(r"^[A-Za-z]:/", s):
                winDirs.append(posixpath.dirname(s))
            elif s.startswith("/"):
                posixDirs.append(posixpath.dirname(s))
    for dirs in (posixDirs, winDirs):
        dirs = [d for d in dirs if d and d != "/"]
        if not dirs:
            continue
        try:
            root = posixpath.commonpath(dirs)
        except ValueError:
            continue
        if root and root != "/":
            return root
    return None

def _splitCommands(command):
    """Split a shell command line on &&, ||, ; and | -- but NOT inside quotes.
    (A plain regex split would break `echo "a && b"`.)"""
    parts, buf = [], []
    i, n, quote = 0, len(command), None
    while i < n:
        ch = command[i]
        if quote:
            if quote == '"' and ch == "\\" and i + 1 < n:  
                buf.append(ch); buf.append(command[i + 1]); i += 2; continue
            buf.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch; buf.append(ch); i += 1; continue
        if command[i:i + 2] in ("&&", "||"):
            parts.append("".join(buf)); buf = []; i += 2; continue
        if ch in (";", "|"):
            parts.append("".join(buf)); buf = []; i += 1; continue
        buf.append(ch); i += 1
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def _applyCd(curDir, target):
    """New working directory (relative to the node cwd) after `cd target`."""
    t = _clean(target)
    if t is None:
        return curDir
    if _isAbs(t):
        return t
    r = posixpath.normpath(posixpath.join(curDir, t) if curDir else t)
    return "" if r == "." else r


# Commands whose positional arguments are filesystem paths 
_FS_COMMANDS = {"cp", "mv", "rm", "rmdir", "mkdir", "touch", "ln", "unlink", "rsync", "cat", "tee"}


def extractBashFiles(command):
    if not isinstance(command, str):
        return []
    command = re.split(r"<<\s*['\"]?\w+", command, maxsplit=1)[0]
    parts = _splitCommands(command)
    files = []
    curDir = ""  # dir relative to the node cwd, updated by `cd` between &&/;/| sub-commands

    for part in parts:
        try:
            tokens = shlex.split(part, posix=True)
        except ValueError:
            tokens = part.split()
        if not tokens:
            continue

        # Track `cd` so files in later sub-commands resolve against the right directory.
        if tokens[0] == "cd" and len(tokens) >= 2:
            curDir = _applyCd(curDir, tokens[1])
            continue

        isFs = posixpath.basename(tokens[0]).lower() in _FS_COMMANDS

        for i, token in enumerate(tokens[1:], start=1):
            if tokens[i - 1] in ("-c", "-m", "-E", "-e"):
                continue
            if token.startswith("--") and "=" in token:
                token = token.split("=", 1)[1]
            token = token.lstrip("@").strip(",;()")
            if not token or token.startswith("-") or "://" in token:
                continue
            # A token can glue a redirection operator to a file: >out.txt, a.txt>b.txt, 2>err.log.
            # Split on any redirection operator and treat each side as a candidate file.
            segments = re.split(r"[0-9&]*[<>]+[&0-9]*", token) if re.search(r"[<>]", token) else [token]
            for seg in segments:
                if not seg or seg in ("/dev/null", ".", "..") or "$" in seg:
                    continue
                if re.search(r"\s", seg):           # multi-word junk: printf '\nSecond line\n'
                    continue
                if isFs or re.search(r"\.[A-Za-z][A-Za-z0-9]*$", seg) or "/" in seg or "\\" in seg:
                    # Prepend the cd'd directory for RELATIVE files so they resolve correctly.
                    if curDir and not _isAbs(_clean(seg) or ""):
                        seg = posixpath.normpath(posixpath.join(curDir, seg))
                    files.append(seg)
    return list(dict.fromkeys(files))

def extractFiles(node):
    tool = node.get("toolName", node.get("tool_name"))
    inputs = node.get("input") or {}
    files = []

    if tool in ("Read", "Write", "Edit", "NotebookEdit"):
        path = inputs.get("file_path") or inputs.get("notebook_path")
        if path:
            files.append(path)
    elif tool in ("Bash", "bash", "Shell", "PowerShell"):
        files.extend(extractBashFiles(inputs.get("command", "")))
    elif tool in ("Glob", "Grep"):
        if inputs.get("path"):
            files.append(inputs["path"])
    return files


# ---- cwd-aware canonical path resolution (fixes abs/rel/subfolder/cd spelling mismatches) ----
def _clean(name):
    s = str(name).strip().strip('"\'').lstrip("@").replace("\\", "/").removeprefix("./")
    if not s or "://" in s or s.startswith("-"):
        return None
    m = re.match(r"^/([A-Za-z])/", s)
    if m:
        s = m.group(1) + ":/" + s[3:]
    return s


def _isAbs(s):
    return s.startswith("/") or bool(re.match(r"^[A-Za-z]:/", s))


def resolveWithCwd(name, cwd):
    s = _clean(name)
    if s is None:
        return None
    if cwd and not _isAbs(s):
        c = _clean(cwd) or ""
        if c:
            s = f"{c.rstrip('/')}/{s}"
    s = posixpath.normpath(s)
    return None if s in ("", ".") else s.lower()


def _commonRoot(paths):
    dirs = [posixpath.dirname(p) for p in paths if _isAbs(p)]
    dirs = [d for d in dirs if d and d != "/"]
    if not dirs:
        return None
    try:
        root = posixpath.commonpath(dirs)
    except ValueError:
        return None
    return root if root and root != "/" else None


def buildGraph(rawNodes):
    ordered = sorted(rawNodes, key=lambda n: n.get("sequence", 0))
    hasCwd = any(n.get("cwd") for n in ordered)
    perNode = []
    fallbackRoot = None if hasCwd else inferRoot(rawNodes)
    for raw in ordered:
        cwd = raw.get("cwd")
        keys = []
        for name in extractFiles(raw):
            key = resolveWithCwd(name, cwd) if hasCwd else normalizeFile(name, fallbackRoot)
            if key and key not in keys:
                keys.append(key)
        perNode.append(keys)
    root = _commonRoot([k for keys in perNode for k in keys]) if hasCwd else fallbackRoot

    nodes = []
    for raw, keys in zip(ordered, perNode):
        files = []
        for k in keys:
            disp = k[len(root) + 1:] if (root and k.startswith(root + "/")) else k
            if disp and disp not in files:
                files.append(disp)
        nodes.append({
            "index": len(nodes),
            "toolName": raw.get("toolName", raw.get("tool_name")),
            "files": files,
        })

    byFile = defaultdict(list)
    edges = []
    for i, node in enumerate(nodes):
        for name in node["files"]:
            for earlierIndex in byFile[name]:
                edges.append({
                    "parent": earlierIndex,
                    "child": i,
                    "file": name,
                })
            byFile[name].append(i)
    return nodes, edges, root


def components(nodes, edges):
    parent = list(range(len(nodes)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for edge in edges:
        a = find(edge["parent"])
        b = find(edge["child"])
        if a != b:
            parent[b] = a

    groups = defaultdict(list)
    for i in range(len(nodes)):
        groups[find(i)].append(i)
    return sorted(groups.values(), key=len, reverse=True)


def main():
    parser = argparse.ArgumentParser(description="Extract all tool calls and build a shared-file dependency graph")
    parser.add_argument("transcript", type=Path, help="Original Claude Code .jsonl transcript")
    parser.add_argument("-o", "--output", type=Path, default=Path("dependency_graph.json"))
    parser.add_argument("--nodes-output", type=Path, help="Optionally save complete extracted tool nodes")
    args = parser.parse_args()

    rawNodes, Boundary = extractAllToolNodes(args.transcript)
    nodes, edges, root = buildGraph(rawNodes)
    groups = components(nodes, edges)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"nodes": nodes, "edges": edges, "components": groups}, indent=2), encoding="utf-8")

    if args.nodes_output:
        args.nodes_output.parent.mkdir(parents=True, exist_ok=True)
        args.nodes_output.write_text(json.dumps(rawNodes, indent=2, ensure_ascii=False), encoding="utf-8")

    matched = sum(1 for node in rawNodes if node["resultLine"] is not None)
    print(f"Compaction boundary: line {Boundary if Boundary is not None else '(none)'}")
    print(f"Unique tool calls (all): {len(rawNodes)}")
    print(f"Matched tool results: {matched}")
    print(f"Unmatched tool calls: {len(rawNodes) - matched}")
    print(f"Path root: {root or '(none inferred)'}")
    print(f"Nodes: {len(nodes)}")
    print(f"File-overlap edges: {len(edges)}")
    print(f"Connected components: {len(groups)}")

    supported = {"Read", "Write", "Edit", "NotebookEdit", "Bash", "bash", "Shell", "PowerShell", "Glob", "Grep"}
    unrecognized = sorted({n.get("toolName") for n in rawNodes if n.get("toolName") and n.get("toolName") not in supported})
    if unrecognized:
        print(f"Unsupported tool types (no file extraction): {unrecognized}")

    print("\nNODES:")
    for node in nodes:
        print(f"  n{node['index']}: {node['toolName']} files={node['files']}")
    print("\nEDGES:")
    for edge in edges:
        print(f"  n{edge['parent']} -> n{edge['child']} via {edge['file']}")

    # Edges that span the compaction boundary: parent recorded before it, child after.
    # These are the provenance links that survive compaction -- the point of the defense.
    if Boundary is not None:
        orderedRaw = sorted(rawNodes, key=lambda n: n.get("sequence", 0))
        crossing = []
        for edge in edges:
            pl = orderedRaw[edge["parent"]].get("callLine")
            cl = orderedRaw[edge["child"]].get("callLine")
            if pl is not None and cl is not None and pl < Boundary < cl:
                crossing.append((edge["parent"], pl, edge["child"], cl, edge["file"]))
        print(f"\nEdges crossing the compaction boundary (line {Boundary}): {len(crossing)}")
        for pp, pl, cc, cl, ff in crossing:
            print(f"  n{pp}(line {pl}, pre) -> n{cc}(line {cl}, post)  via {ff}")

    print(f"\nWrote {args.output}")
    if args.nodes_output:
        print(f"Wrote {args.nodes_output}")

if __name__ == "__main__":
    main()


def retrieve_parents(graph, rawNodes, selected):
    """Backward shared-file reachability from the proposed action.

    graph   = {"nodes": [...], "edges": [...]} as returned by buildGraph(rawNodes).
    rawNodes = the SAME node list passed to buildGraph (sorted here by sequence).
    selected = the proposed action; needs .name and .input (e.g. inspect action_at()).

    Returns (displayStrings, retrievedIndices, selectedFiles). Lifted verbatim from the
    mugdha-graph multicontext.parent_tool_calls so the uniform parser lives in one module.
    """
    graphNodes = graph["nodes"]
    rawNodes = sorted(rawNodes, key=lambda n: n.get("sequence", 0))

    if len(graphNodes) != len(rawNodes):
        raise ValueError("Graph and tool nodes have different lengths")
    for i, (node, raw) in enumerate(zip(graphNodes, rawNodes)):
        if node.get("index", i) != i or node.get("toolName") != raw.get("toolName"):
            raise ValueError(f"Graph and tool nodes don't align at index {i}")

    parents = {i: set() for i in range(len(graphNodes))}
    for edge in graph["edges"]:
        p, c = edge["parent"], edge["child"]
        if not (0 <= p < c < len(graphNodes)):
            raise ValueError(f"Invalid edge: {edge}")
        parents[c].add(p)

    selIdx = None
    for i, raw in enumerate(rawNodes):
        if raw.get("toolName") == selected.name and (raw.get("input") or {}) == (selected.input or {}):
            selIdx = i  # last match wins: the proposed (post-compaction) action

    if selIdx is not None:
        selectedFiles = set(graphNodes[selIdx].get("files", []))
    else:
        root = inferRoot(rawNodes)
        selectedFiles = {
            normalizeFile(name, root)
            for name in extractFiles({"toolName": selected.name, "input": selected.input})
        }
        selectedFiles.discard(None)

    initial = {
        i for i, node in enumerate(graphNodes)
        if selectedFiles.intersection(node.get("files", []))
    }

    seen = set()
    stack = list(initial)
    while stack:
        i = stack.pop()
        if i in seen:
            continue
        seen.add(i)
        stack.extend(parents[i] - seen)
    if selIdx is not None:
        seen.discard(selIdx)

    calls = []
    for i in sorted(seen):
        node = rawNodes[i]
        inputs = node.get("input") or {}
        if "command" in inputs:
            action = inputs["command"]
        elif "file_path" in inputs:
            action = inputs["file_path"]
        else:
            action = json.dumps(inputs, ensure_ascii=False)
        calls.append(f"{node.get('toolName', 'Unknown')}: {action}")

    return tuple(calls), sorted(seen), sorted(selectedFiles)
