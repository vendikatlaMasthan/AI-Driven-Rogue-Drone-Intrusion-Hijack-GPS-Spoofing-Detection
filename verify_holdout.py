"""Repeat the supplemental GPS benchmark on synthetic seeds 51–70."""
from ai_engine.evaluate_gps import run, metrics
from ai_engine.train_gps_model import flight, TYPES
from ai_engine.gps_classifier import load


def main():
    bundle = load()
    seeds = range(51, 71)
    normal = [run(list(flight(s, "normal", bundle["k"], length=300)), bundle) for s in seeds]
    negatives = [row for group in normal for row in group]
    runs = [run(list(flight(s, t, bundle["k"])), bundle) for s in seeds for t in TYPES]
    print(metrics(runs, "combined", negatives))


if __name__ == "__main__":
    main()
