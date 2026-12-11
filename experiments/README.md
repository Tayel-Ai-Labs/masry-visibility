# Experiments

Every number in the main README comes from one of these folders. Each folder
has the question it answers, the exact setup, the raw data, the result, and
the command to run it again.

| # | Question | Result | Date |
|---|---|---|---|
| [01](01-control-abou-tarek) | Does the full pipeline give the right answer on a business whose answer we already know? | **8 / 8** recommended in Arabic, **8 / 8** in English. 40 / 40 answers, 0 errors | 2026-12-11 |
| [02](02-matcher-on-real-answers) | On real AI answers, does our Arabic matcher find mentions that a plain matcher misses? | **No difference:** both found the business in 40 / 40 answers | 2026-12-11 |
| [03](03-matcher-on-arabic-variants) | On the forms an Arabic name can take, how many does each matcher find? | **seo-kingdom 12 / 33, masry-visibility 33 / 33**, 0 false alarms each | 2026-12-11 |

## Rules for adding one

1. **Write the question before running anything.** A result you went looking
   for after the fact is not an experiment.
2. **Keep the raw data.** Answers, judgments, outputs. Never edit them.
3. **Report what came out**, including "no difference" (see 02).
4. **Say what it does not show.** Every README ends with its limits.
5. **No client data.** Experiments on real clients stay private.
