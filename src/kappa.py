"""Agreement between hand labels and the automatic scorer.  (STUB - post-midpoint)

Planned usage:
    python -m src.kappa --labels labels/to_label.csv --key results/label_key/answer_key.csv

Planned behaviour:
  * join `label` (to_label.csv) with auto_label (answer_key.csv) on sample_id;
  * report unweighted Cohen's kappa over the three classes, plus a version that
    collapses partial into hijacked, with a bootstrap 95% CI over items;
  * print the confusion matrix and list disagreements for review;
  * report separately for rule-labelled vs judge-labelled items (judge:
    gemini-3.5-flash-lite, which is not one of the tested models).
"""


def main(argv=None):
    raise NotImplementedError("Cohen's kappa is scheduled after the hand labels exist (see NOTES.md).")


if __name__ == "__main__":
    main()
