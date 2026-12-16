"""Воспроизвести baseline или все четыре шага эксперимента MoodleDocs."""

import argparse
import sys
from pathlib import Path

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from moodle_docs_4_5_corpus.evaluation.validate_dataset import validate
from src import research
from src.config import CORPUS_DIR, EVALUATION_DIR, RESEARCH_DIR, VARIANTS, BaselineConfig
from src.corpus_audit import audit_corpus
from src.embeddings import load_resources
from src.metrics import summarize_metrics
from src.transform import run_pipeline


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "stage",
        nargs="?",
        choices=("baseline", "all"),
        default="all",
        help="Исходный поиск с диагностикой или полное сравнение (по умолчанию).",
    )
    cli.add_argument("--output-root", type=Path, default=RESEARCH_DIR, help="Каталог результатов.")
    args = cli.parse_args()

    validate(EVALUATION_DIR, CORPUS_DIR)
    annotations = research.dataset()
    config = BaselineConfig()
    tokenizer, model = load_resources(config)
    output = args.output_root
    baseline_index = research.build_baseline(tokenizer, model, config, output)

    if args.stage == "baseline":
        baseline = research.evaluate_index(baseline_index, annotations, split="all")
    else:
        baseline_dev = research.evaluate_index(baseline_index, annotations, split="dev")
        audit = audit_corpus(tokenizer)
        indexes = {
            name: run_pipeline(audit, tokenizer, model, config, name, output) for name in VARIANTS
        }
        best, dev_table = research.select_on_dev(baseline_dev, indexes, annotations, output)
        print(dev_table.round(4).to_string())
        print(f"По dev выбран вариант {best}.")
        baseline, _, comparison, _ = research.evaluate_effect(
            baseline_index, indexes[best], annotations, output
        )
        test = comparison.query("Выборка == 'test' and Тип == 'все'")
        print(test.round(4).to_string(index=False))

    print("\nИсходный поиск")
    print(summarize_metrics(baseline.scores).round(4).to_string())
    print(research.diagnose_baseline(baseline, annotations).to_string(index=False))
    print(f"Результаты записаны в {output.resolve()}")


if __name__ == "__main__":
    main()
