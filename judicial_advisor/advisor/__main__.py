import argparse
import json
import sys
from pathlib import Path

from . import report, tables, validation, web
from .engine import CRITERIA, STATUS_UK, InputError, assess, normalise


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
    v.add_argument("--figures", action="store_true", help="також побудувати рисунки")
    s = sub.add_parser("serve", help="запустити вебінтерфейс")
    s.add_argument("--port", type=int, default=8000)
    g = sub.add_parser("agreement", help="узгодженість двох кодувальників")
    g.add_argument("first")
    g.add_argument("second")
    f = sub.add_parser("form", help="створити порожню форму для кодування справи")
    f.add_argument("file")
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
            tables.write(results, out / "tables")
            print(f"Звіт: {out / 'validation_report.md'}, таблиці: {out / 'tables'}")
            if args.figures:
                try:
                    from . import figures
                except ImportError:
                    sys.exit("Для рисунків потрібен matplotlib: pip install -r requirements-demo.txt")
                figures.write(results, out / "figures")
                print(f"Рисунки: {out / 'figures'}")
        elif args.cmd == "serve":
            web.serve(args.port)
        elif args.cmd == "form":
            blank = {"title": "", "facts": {k: {"question": c["question"], "value": "unknown",
                                                "source": ""} for k, c in CRITERIA.items()}}
            with open(args.file, "x", encoding="utf-8") as out:  # наявний файл не перезаписуємо
                json.dump(blank, out, ensure_ascii=False, indent=2)
            print(f"Форму створено: {args.file}")
        else:
            a, b = ({k: x["value"] for k, x in normalise(read(p)["facts"]).items()}
                    for p in (args.first, args.second))
            differ = [k for k in CRITERIA if a[k] != b[k]]
            print(f"Збіг: {len(a) - len(differ)} з {len(a)}. Каппа Коена: {validation.kappa(a, b):.2f}")
            for k in differ:
                print(f"[{k}] {a[k]} / {b[k]}: {CRITERIA[k]['question']}")
    except (InputError, OSError, KeyError, ValueError) as exc:
        sys.exit(f"Помилка: {exc}")


if __name__ == "__main__":
    main()
