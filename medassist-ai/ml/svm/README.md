# MedAssist AI – Module 3: SVM Disease Prediction (ml/svm)

An **educational** Support Vector Machine (SVM) that predicts a disease label from a list of symptoms.
It is **not** a medical diagnosis tool. It is trained on a public dataset, and its output must never be
presented to a user as a diagnosis.

This folder holds only the independent SVM pipeline. It is **not** connected to FastAPI, React or
PostgreSQL yet. After the team compares all algorithms, the chosen model will be integrated separately.

## 1. Dataset

File: `datasets/DiseaseAndSymptoms.csv` (in the project's `datasets/` folder, not copied here).

| Item | Value |
|---|---|
| Target | `Disease` |
| Features | `Symptom_1` … `Symptom_17` (symptom names, many cells empty) |
| Initial inspection | 4,920 rows, 18 columns, 41 diseases |

Run `explore_dataset.py` to get the real numbers for your copy (missing values, duplicates, symptom
count). It saves them to `model/exploration_report.txt`.

## 2. Folder structure

```text
ml/svm/
├── dataset/               (empty on purpose - the CSV stays in ../../datasets/)
├── model/                 (created by the scripts: saved model, metrics, confusion matrix)
├── explore_dataset.py     Task A  - reads the CSV and prints a report
├── preprocessing.py       Task B  - cleaning + multi-hot encoding + prediction helper
├── train_model.py         Task C  - split, choose the SVM setting, train, save
├── evaluate_model.py      Task D  - accuracy, precision, recall, F1, confusion matrix
├── test_model.py          Task E  - PASS/FAIL checks on the saved model
├── requirements.txt       package versions
└── README.md
```

## 3. Preprocessing (`preprocessing.py`)

1. **Clean text:** trim spaces, lower-case symptoms, fix names such as `dischromic _patches`.
2. **Empty cells** are ignored (an empty slot just means "no more symptoms").
3. **Each row becomes a set of symptoms.** The slot position (Symptom_1 vs Symptom_5) means nothing.
4. **Duplicates are removed by default.** Two rows are duplicates if they have the same disease and the
   same *set* of symptoms. Without this, identical rows land in both the training and test parts, and
   the test score looks better than it really is. Use `--keep-duplicates` to compare.
5. **Multi-hot encoding:** one 0/1 column per symptom (1 = present). All features are on the same scale,
   so no extra scaling is needed, and SVMs work well on this kind of data.
6. **No data leakage:** the data is split first, and the symptom columns are learned from the training
   rows only. The test rows are not used to choose anything.

## 4. The SVM

A Support Vector Machine finds the boundary that separates classes with the widest possible margin.

* **LinearSVC** – a straight-line boundary. Fast, a good baseline for many 0/1 features.
* **SVC with RBF kernel** – a curved boundary. More flexible but slower.
* **C** – how strictly the model fits the training data (small = simpler, large = tighter fit).

`train_model.py` compares LinearSVC (C = 0.1, 1, 10) and RBF SVC (C = 1, 10) using 5-fold
cross-validation **inside the training rows**, picks the best by macro F1, and re-trains it on all
training rows. `random_state=42` makes every run repeatable.

## 5. How to run (Windows PowerShell)

Open PowerShell in the `ml/svm` folder:

```powershell
cd "C:\Users\Sanjitha Reddy\internship-MedAssist\MedAssist Project\medassist-ai\ml\svm"

.\.venv\Scripts\python.exe explore_dataset.py    # 1. look at the data
.\.venv\Scripts\python.exe train_model.py        # 2. train and save the model
.\.venv\Scripts\python.exe evaluate_model.py     # 3. measure it on unseen rows
.\.venv\Scripts\python.exe test_model.py         # 4. PASS/FAIL checks
```

Optional comparison (keeps duplicates; expect inflated scores): `train_model.py --keep-duplicates`.

## 6. Output files (`model/`)

| File | What it is |
|---|---|
| `svm_model.joblib` | the trained SVM + symptom encoder + settings (what FastAPI will load later) |
| `test_split.joblib` | the unseen test rows and the predictions made for them |
| `training_summary.json` | counts, cross-validation scores, chosen model |
| `exploration_report.txt` | output of `explore_dataset.py` |
| `metrics.json`, `evaluation_report.txt`, `classification_report.txt` | evaluation results |
| `confusion_matrix.csv`, `confusion_matrix.png` | confusion matrix |

## 7. Evaluation metrics

* **Accuracy** – share of test rows predicted exactly right.
* **Precision** – when the model says "disease X", how often is it right?
* **Recall** – of all real "disease X" rows, how many did the model find?
* **F1-score** – balance of precision and recall.
* **Macro average** – score per disease, then averaged, so every disease counts equally (the main
  summary here). **Weighted average** – diseases with more test rows count more.
* **Confusion matrix** – rows = true disease, columns = predicted disease; the diagonal is correct.

## 8. Results (fill in from your real run)

> These numbers must be copied from `model/evaluation_report.txt` after running the scripts on the real
> dataset. Do not write numbers that were not produced by your own run.

| Item | Value |
|---|---|
| Rows used / train / test | |
| Chosen model | |
| Accuracy | |
| Precision / Recall / F1 (macro) | |
| Precision / Recall / F1 (weighted) | |
| `test_model.py` | _ of _ checks passed |

## 9. Limitations

* Educational model on a public dataset; **not clinically validated** and not medical advice.
* Public symptom datasets are often small, repetitive or artificially generated, so a high score here
  does **not** mean the model would work on real patients.
* Duplicate rows inflate scores unless removed; the whole team should use the **same duplicate and
  split policy** so the model comparison is fair.
* The "score" returned by `predict_top_k` is an SVM decision value, **not** a probability.
* The model only knows the symptoms in this dataset. The Module 2 symptom list must be matched to the
  dataset's symptom names before the two modules are connected.
* The saved `.joblib` files only load safely with the same scikit-learn version
  (recorded in `requirements.txt` and `training_summary.json`). Only load model files you created yourself.
