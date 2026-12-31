# Movie Recommendations with MLlib.py: For a new developer

## Overview

- The notebook trains MLlib ALS (Alternating Least Squares) models on MovieLens ratings, searches a small parameter grid, and scores predictions with RMSE and R-squared. ([cell 16, L262](notebook.py#L262), [cell 16, L276](notebook.py#L276))
- Despite the title, the models only predict ratings for user-movie pairs already in `test`; no cell generates a list of recommended movies. ([cell 1, L2](notebook.py#L2), [cell 18, L315-L316](notebook.py#L315-L316))
- The code needs a Python 2 runtime: it uses print statements, `long`, `urllib.quote` and `itervalues`. ([cell 9, L111](notebook.py#L111), [cell 7, L69](notebook.py#L69), [cell 4, L41](notebook.py#L41), [cell 9, L105](notebook.py#L105))

## Structure

- Cells 12, 13 and 14 each train a rank 10, lambda 0.01 model. Cells 12 and 13 use 5 iterations and `computeRmse`; cell 14 uses 10 and `RegressionMetrics`. ([cell 12, L158-L161](notebook.py#L158-L161), [cell 13, L186-L189](notebook.py#L186-L189), [cell 14, L205-L208](notebook.py#L205-L208), [cell 14, L217](notebook.py#L217))
- Cell 16 runs the grid search and stores the winner in `best*` variables; cell 18 trains again with the winning parameters instead of reusing `bestModel`. ([cell 16, L280](notebook.py#L280), [cell 18, L312](notebook.py#L312))
- `model`, `predictions`, `scoreAndLabels` and `metrics` are reassigned in cells 14, 16 and 18, so the inspection cells at the end show whichever of these ran last. ([cell 14, L212](notebook.py#L212), [cell 16, L266](notebook.py#L266), [cell 18, L316](notebook.py#L316), [cell 21, L339](notebook.py#L339), [cell 25, L357](notebook.py#L357))

## Inputs and outputs

- Cell 4 mounts the S3 bucket at `/mnt/mdl`, but the data is read from `/mnt/tardis6`. That second mount must already exist; nothing here creates it. ([cell 4, L43](notebook.py#L43), [cell 4, L46](notebook.py#L46), [cell 7, L78](notebook.py#L78))
- The AWS keys and bucket name are placeholders to replace before cell 4 can mount anything. Real keys typed here would sit in plain text in the notebook and in the mount URL. ([cell 4, L39-L42](notebook.py#L39-L42), [cell 4, L46](notebook.py#L46))
- Three `::`-delimited text files are read: `ratings.dat`, `movies.dat` and `personalRatings.txt`. ([cell 7, L68](notebook.py#L68), [cell 7, L78](notebook.py#L78), [cell 7, L81](notebook.py#L81), [cell 7, L84](notebook.py#L84))
- The grid search keeps its winning model only in the variable `bestModel`, and its settings and scores in other `best*` variables; the settings and scores are also printed. ([cell 16, L280](notebook.py#L280), [cell 16, L285-L289](notebook.py#L285-L289), [cell 16, L292](notebook.py#L292))

## Data flow

- `parseRating` turns each line into (last digit of timestamp, `Rating(user, product, rating)`), where `product` is the movie ID. The split discards the timestamp digit. ([cell 7, L69](notebook.py#L69), [cell 11, L128](notebook.py#L128))
- `movies` is a plain Python dict of movieId to title collected to the driver, not the "Dictionary RDD" its comment claims. ([cell 7, L80-L81](notebook.py#L80-L81))
- For evaluation, `predictions` and `ratingsTuple` are keyed by (user, product) and joined, giving `scoreAndLabels` as (predicted, actual) pairs for `RegressionMetrics`. ([cell 16, L266-L268](notebook.py#L266-L268), [cell 16, L271](notebook.py#L271))
- `personalRatings` never reaches a model: training uses only `training`, which is split from `ratings`. ([cell 7, L84](notebook.py#L84), [cell 11, L128](notebook.py#L128), [cell 18, L312](notebook.py#L312))

## Rules it applies

- Ratings are split randomly, about 80% `training` and 20% `test`, with seed 8. There is no separate validation set. ([cell 11, L128](notebook.py#L128))
- The grid search tries eight combinations: rank 8 or 12, lambda (regularisation) 0.01 or 0.1, and 10 or 20 iterations. ([cell 16, L245-L247](notebook.py#L245-L247), [cell 16, L261](notebook.py#L261))
- The best model is the one with the strictly lowest test RMSE, so the earlier combination wins a tie. R-squared is recorded but does not affect the choice. ([cell 16, L279](notebook.py#L279), [cell 16, L286](notebook.py#L286))
- `computeRmse` sums squared errors over joined pairs but divides by the `n` passed in. If ALS returns no prediction for some pairs, such as users absent from training, RMSE is understated. ([cell 13, L180-L183](notebook.py#L180-L183), [cell 13, L192](notebook.py#L192))

## Surprises

- A clean run stops at cell 12: `validation` and `numValidation` are never defined, because the split creates only `training` and `test`. Cell 13 is the working version, using `test`. ([cell 12, L164](notebook.py#L164), [cell 11, L128](notebook.py#L128), [cell 13, L192](notebook.py#L192))
- Cell 24 also fails: `personalRatings` is an RDD, which does not support indexing with `[1]`. ([cell 24, L353](notebook.py#L353), [cell 7, L84](notebook.py#L84))
- `numMovies` is not a movie count. It adds up the character lengths of all titles, yet is printed as the total number of movies; `len(movies)` would give the count. ([cell 9, L105](notebook.py#L105), [cell 9, L112](notebook.py#L112))
- The best parameters are chosen on `test`, and the final model is scored on `test` too, so the reported RMSE is likely optimistic. Cell 13 also labels its test RMSE "validation". ([cell 16, L265](notebook.py#L265), [cell 16, L279](notebook.py#L279), [cell 18, L315](notebook.py#L315), [cell 13, L192-L193](notebook.py#L192-L193))
- `personalData` looks fine when cell 19 runs because `map` is lazy, but any action on it will fail: each element is a (digit, Rating) tuple with no `.user`. ([cell 19, L325](notebook.py#L325), [cell 7, L69](notebook.py#L69))
- The markdown says the final model uses rank 8, 30 iterations and lambda 0.01. The code uses the grid winner, and 30 iterations is not in the grid. ([cell 17, L302](notebook.py#L302), [cell 18, L312](notebook.py#L312), [cell 16, L247](notebook.py#L247))
- Cell 13 prints lambda as 0.0 although 0.01 is used, because `%.1f` rounds to one decimal. ([cell 13, L188](notebook.py#L188), [cell 13, L194](notebook.py#L194))
