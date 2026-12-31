# Movie Recommendations with MLlib.py: For an AI coding agent

## Invariants

- Keep this notebook on a Python 2 runtime, or port it all at once. Print statements, `long`, `itervalues` and `urllib.quote` all break on Python 3. ([cell 4, L41](notebook.py#L41), [cell 7, L69](notebook.py#L69), [cell 9, L105](notebook.py#L105), [cell 9, L111](notebook.py#L111))
- Treat `ratings` and `personalRatings` as RDDs of `(timestamp % 10, Rating)`, not of `Rating`. Unwrap with `.values()` or `x[1]` before accessing `.user`, `.product` or `.rating`. ([cell 7, L69](notebook.py#L69), [cell 11, L128](notebook.py#L128))
- Preserve the positional order rank, iterations, lambda in `ALS.train`. The grid loop unpacks rank, lambda, iterations, so copying that order into the call would swap two parameters. ([cell 16, L261-L262](notebook.py#L261-L262))
- Keep the 4:1 split weights and seed 8 when comparing RMSE before and after a change; every model trains and is scored on this one split. ([cell 11, L128](notebook.py#L128))

## Shared state and ordering

- A clean run stops at cell 12: `validation` and `numValidation` are never defined, because the split creates only `training` and `test`. Remove cell 12 or define them; cell 13 is the same code using `test`. ([cell 12, L164](notebook.py#L164), [cell 11, L128](notebook.py#L128), [cell 13, L192](notebook.py#L192))
- The mount cell creates `/mnt/mdl`, but all reads use `/mnt/tardis6`, which this notebook never mounts. Without that pre-existing mount, the listing and loads fail; changing `MOUNT_NAME` alone does not redirect them. ([cell 4, L43](notebook.py#L43), [cell 5, L50](notebook.py#L50), [cell 7, L78](notebook.py#L78))
- Cells 14, 16 and 18 all overwrite `model`, `predictions`, `scoreAndLabels` and `metrics`. Cells 21, 25 and 26 show whichever ran last; after the grid loop alone, that is the last combination, not the best. ([cell 14, L208](notebook.py#L208), [cell 16, L271](notebook.py#L271), [cell 18, L321](notebook.py#L321), [cell 21, L339](notebook.py#L339))
- Run cell 16 before cell 18, which takes its hyperparameters from `bestRank`, `bestNumIteration` and `bestLambda_`. Cell 17's text claims rank 8, 30 iterations, lambda 0.01, but 30 is not in the grid. ([cell 18, L312](notebook.py#L312), [cell 17, L302](notebook.py#L302), [cell 16, L247](notebook.py#L247))
- `computeRmse` is defined identically in cells 12, 13 and 20, and the last executed definition wins. Edit all copies or consolidate them; cell 20 also relies on `sqrt` and `add` imported in earlier cells. ([cell 12, L150](notebook.py#L150), [cell 13, L174-L175](notebook.py#L174-L175), [cell 20, L329](notebook.py#L329))

## Risky areas

- `computeRmse` inner-joins predictions to ratings but divides by the full count `n`. Pairs the model cannot predict add no error yet enlarge the denominator, so RMSE is understated. ([cell 13, L180-L183](notebook.py#L180-L183), [cell 13, L183](notebook.py#L183))
- `RegressionMetrics` scores only test pairs that survive the inner join; users or movies absent from training vanish silently. Do not compare its RMSE directly with `computeRmse`, which uses a different denominator. ([cell 14, L214](notebook.py#L214), [cell 14, L217](notebook.py#L217), [cell 13, L183](notebook.py#L183))
- The grid search selects the lowest RMSE on `test`, and cell 18 scores on the same `test`. The final metrics are therefore optimistic; add a separate validation split before treating them as held-out performance. ([cell 16, L265](notebook.py#L265), [cell 16, L279](notebook.py#L279), [cell 18, L315](notebook.py#L315))
- Cell 18 retrains instead of reusing `bestModel`, and no `ALS.train` call passes a seed. The final model may differ from the grid winner; pass a seed or use `bestModel`. ([cell 16, L280](notebook.py#L280), [cell 18, L312](notebook.py#L312))
- `numMovies` is wrong: `movies` maps ID to title string, so the sum counts title characters, yet it is printed as the total number of movies. Use `len(movies)`. ([cell 7, L74](notebook.py#L74), [cell 9, L105](notebook.py#L105), [cell 9, L112](notebook.py#L112))
- Cell 24 always fails because `personalRatings` is an RDD and cannot be indexed. Delete the cell or use `take()`; otherwise Run All stops here even after cell 12 is fixed. ([cell 24, L353](notebook.py#L353), [cell 7, L84](notebook.py#L84))
- `personalData` hides a lazy failure: it reads `p.user` on `(digit, Rating)` tuples, so the first action on it raises an AttributeError. Map over `personalRatings.values()` instead. ([cell 19, L325](notebook.py#L325), [cell 7, L84](notebook.py#L84))
- Cell 4 changes workspace state by mounting S3 with keys embedded in the URI. Do not commit real keys in place of the placeholders, and guard reruns: mounting an already used mount point errors. ([cell 4, L39-L40](notebook.py#L39-L40), [cell 4, L46](notebook.py#L46))

## How to check a change is safe

- Clear state and run top to bottom after fixing cells 12 and 24. A warm session can hide the undefined names if `validation` and `numValidation` remain from earlier work. ([cell 12, L164](notebook.py#L164), [cell 24, L353](notebook.py#L353))
- Compare `scoreAndLabels.count()` with `numTest` after any split, join or model change. The inner join drops test ratings that got no prediction, so RMSEs computed with different gaps cover different rows and are not directly comparable. ([cell 11, L132](notebook.py#L132), [cell 18, L318](notebook.py#L318), [cell 18, L321](notebook.py#L321))
- After cell 18, compare `metrics.rootMeanSquaredError` with `bestTestRmse`. Expect small differences while training is unseeded; investigate a large one as a parameter-order or stale-state error. ([cell 16, L285](notebook.py#L285), [cell 18, L312](notebook.py#L312), [cell 18, L321](notebook.py#L321))
- Do not verify lambda from the printed RMSE line: `%.1f` displays 0.01 as 0.0. Inspect `lambda_` directly or widen the format. ([cell 13, L188](notebook.py#L188), [cell 13, L194](notebook.py#L194))
- Force an action such as `personalData.take(1)` after editing cell 19 or `parseRating`. Defining the RDD successfully proves nothing, because the map is lazy. ([cell 19, L325](notebook.py#L325))
