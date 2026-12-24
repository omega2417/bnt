import argparse
import json
import sys
from pathlib import Path

from . import report, validation, web
from .engine import STATUS_UK, InputError, assess


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def show(r):
    print(f"{r['title']}\n\n{r['signal_text']}\n")
    for f in r["findings"]:
        if f["status"] in ("defect", "warning", "conflict"):
            print(f"[{f['id']}] {STATUS_UK[f['status']]}: {f['question']}\n     {f['why']}")
    for d in r["derived"]:
        print(f"[{d['id']}] {d['text']}")
    print("\nЩо ще з'ясувати:")
    for q in r["next_questions"]:
        print(f"[{q['id']}] {q['question']}\n     Докази: {q['evidence_needed']}")
    print(f"\n{r['boundary']}")


def main():
    ap = argparse.ArgumentParser(prog="advisor", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("assess", help="оцінити справу з файлу JSON")
    a.add_argument("file")
    a.add_argument("--json", action="store_true")
    v = sub.add_parser("validate", help="запустити валідацію і записати звіт")
    v.add_argument("--out", default="reports")
    s = sub.add_parser("serve", help="запустити вебінтерфейс")
    s.add_argument("--port", type=int, default=8000)
    g = sub.add_parser("agreement", help="узгодженість двох кодувальників")
    g.add_argument("first")
    g.add_argument("second")
    args = ap.parse_args()
    try:
        if args.cmd == "assess":
            result = assess(read(args.file))
            print(json.dumps(result, ensure_ascii=False, indent=2)) if args.json else show(result)
        elif args.cmd == "validate":
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            results = validation.run_all()
            (out / "validation.json").write_text(
                json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            (out / "validation_report.md").write_text(report.markdown(results), encoding="utf-8")
            print(f"Звіт: {out / 'validation_report.md'}")
        elif args.cmd == "serve":
            web.serve(args.port)
        else:
            answers = [{k: f["value"] for k, f in read(p)["facts"].items()}
                       for p in (args.first, args.second)]
            print(f"Каппа Коена: {validation.kappa(*answers):.2f}")
    except (InputError, OSError, KeyError, ValueError) as exc:
        sys.exit(f"Помилка: {exc}")


if __name__ == "__main__":
    main()
