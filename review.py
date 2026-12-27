"""Create an offline review folder or reproduce a saved result from source inputs."""
import argparse
import json
import math
import sys
import tempfile
import webbrowser
from pathlib import Path

from bench import evaluate, load, sarif, unique
from demo import demo, save_dashboard
from scoring import compare_runs


def score(key, report, evidence=None, baseline=None):
    manifest = load(key)
    bundle = load(evidence) if evidence else None
    if evidence and bundle is None:
        raise ValueError("The evidence bundle cannot be null")
    result = evaluate(manifest, load(report), bundle)
    if baseline:
        compare_runs(evaluate(manifest, load(baseline), bundle), result)
    return result


def same_json(a, b):
    """Compare parsed JSON, allowing browsers to serialize 1.0 as 1, but never true."""
    if type(a) in (int, float):
        return type(b) in (int, float) and math.isfinite(b) and a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same_json(v, b[k]) for k, v in a.items())
    if isinstance(a, list):
        return len(a) == len(b) and all(same_json(x, y) for x, y in zip(a, b))
    return a == b


def verify(result, path):
    with Path(path).open("rb") as f:
        raw = f.read(32_000_001)
    if len(raw) > 32_000_000:
        raise ValueError("Saved result exceeds 32 MB")
    saved = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    if not same_json(result, saved):
        raise ValueError("Result differs. Check the evaluator version, inputs and saved JSON.")


def export(result, parent):
    """Create a fresh directory. Stage the three files before moving them."""
    parent = Path(parent)
    with tempfile.TemporaryDirectory(dir=parent) as stage:
        tmp = Path(stage)
        for name, data in (("result.json", result), ("candidate.sarif", sarif(result))):
            with (tmp / name).open("x", encoding="utf-8") as f:
                json.dump(data, f, allow_nan=False, separators=(",", ":"))
                f.write("\n")
        save_dashboard(result, tmp / "review.html")
        folder = Path(tempfile.mkdtemp(prefix="VerdictBench-", dir=parent))
        # An incomplete move is recognizable by the absence of review.html.
        for name in ("result.json", "candidate.sarif", "review.html"):
            (tmp / name).rename(folder / name)
    return folder


def choose(packet=False):
    import tkinter as tk
    from tkinter import filedialog as files, messagebox
    root = tk.Tk()
    root.withdraw()

    def pick(title):
        return files.askopenfilename(title=title, filetypes=[("JSON", "*.json")])

    try:
        key = pick("1. Select the reviewer key")
        if not key:
            return
        if packet:
            from prepare import write_packet
            bundle = pick("2. Select the reviewed evidence bundle")
            if not bundle:
                return
            target = files.asksaveasfilename(title="Choose a NEW packet filename",
                                             defaultextension=".json", confirmoverwrite=False)
            if target:
                write_packet(key, bundle, target)
                messagebox.showinfo("Packet saved", "Contains raw observations and IDs. "
                                    "Check for private data and answer clues before sharing.")
            return
        report = pick("2. Select the candidate assessment")
        if not report:
            return
        evidence = None
        data = load(key)
        if isinstance(data, dict) and "sha256" in data:
            evidence = pick("3. Select the evidence bundle for this key")
            if not evidence:
                return
        baseline = None
        if messagebox.askyesno("Comparison", "Compare with an earlier assessment?"):
            baseline = pick("Select the baseline assessment")
            if not baseline:
                return
        result = score(key, report, evidence, baseline)
        if messagebox.askyesno("Reproduce", "Check an existing result.json?\nChoose No to create a new report."):
            saved = pick("Select the saved result JSON")
            if saved:
                verify(result, saved)
                messagebox.showinfo("Reproduced", "The saved JSON matches the recalculated result.")
            return
        parent = files.askdirectory(title="Choose where to save the new review folder")
        if parent:
            open_review(export(result, parent))
    finally:
        root.destroy()


def open_review(folder):
    path = (folder / "review.html").resolve()
    print("Open", path)
    if not webbrowser.open(path.as_uri()):
        print("Open review.html in your browser manually.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="use the included fictional comparison")
    group.add_argument("--choose", action="store_true", help="open the file picker")
    group.add_argument("--packet", action="store_true", help="choose inputs for an assessor packet")
    group.add_argument("--key", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--baseline", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--verify", type=Path, help="compare a saved JSON result with a fresh evaluation")
    action.add_argument("--out", type=Path, help="existing parent directory for a new review folder")
    parser.add_argument("--open", action="store_true", help="open the new HTML report")
    args = parser.parse_args(argv)
    if not args.key and (args.report or args.baseline or args.evidence):
        parser.error("Use --key with raw assessment inputs")
    if args.key and not args.report:
        parser.error("--key requires --report")
    if (args.choose or args.packet) and (args.verify or args.out or args.open):
        parser.error("--choose prompts for all options")
    if args.verify and args.open:
        parser.error("Verification does not create a new report")
    try:
        if args.choose or args.packet:
            choose(packet=args.packet)
            return 0
        data = demo() if args.demo else score(args.key, args.report, args.evidence, args.baseline)
        if args.verify:
            verify(data, args.verify)
            print("Reproduced. Saved JSON matches the recalculated result.")
        else:
            folder = export(data, args.out or Path.cwd())
            print("Saved", folder)
            if args.open:
                open_review(folder)
        print("Assessment verdict", data["verdict"], data["counts"])
        if args.demo:
            print("The fictional assessment includes deliberate errors. FAIL is expected.")
        return 0
    except ImportError:
        print("The file picker needs Python with Tk support. Use --help for CLI options.", file=sys.stderr)
        return 2
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        print("Review failed:", ascii(str(exc)), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
