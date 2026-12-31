# Movie Recommendations with MLlib.py: For a manager

## What it does

- It learns from past film ratings to predict how people would rate films, then compares several versions of the prediction method to find the most accurate. ([cell 16, L262](notebook.py#L262), [cell 16, L279-L280](notebook.py#L279-L280))
- Despite its title, it only predicts scores for films people have already rated, so the business gets no list of films to recommend. ([cell 1, L2](notebook.py#L2), [cell 18, L315-L316](notebook.py#L315-L316))

## How a run works

- About 80% of the ratings are used for learning, and the remaining 20% are held back to check accuracy. ([cell 11, L128](notebook.py#L128))
- It tries eight combinations of settings, then builds the final version again using the winning combination. ([cell 16, L245-L247](notebook.py#L245-L247), [cell 18, L312](notebook.py#L312))

## Rules that decide the result

- The winner is the version with the smallest typical prediction error on the held-back ratings; no business measure, such as sales or customer satisfaction, influences the choice. ([cell 16, L274](notebook.py#L274), [cell 16, L279](notebook.py#L279))
- Ratings for which no prediction can be made are left out of the comparison's accuracy score, so it may hide weak coverage of new customers or films. ([cell 16, L268](notebook.py#L268))
- The written description promises 30 learning rounds, but only 10 or 20 are tried, so do not quote the described settings as those behind the results. ([cell 17, L302](notebook.py#L302), [cell 16, L247](notebook.py#L247), [cell 18, L312](notebook.py#L312))

## What could go wrong

- A full run cannot finish because an early accuracy check needs data that is never created; any later results shown came from running steps selectively. ([cell 11, L128](notebook.py#L128), [cell 12, L164](notebook.py#L164))
- The same held-back ratings both pick the winner and score it, so reported accuracy is probably flattering and real-world performance could disappoint. ([cell 16, L265](notebook.py#L265), [cell 16, L279](notebook.py#L279), [cell 18, L315](notebook.py#L315))
- The reported total number of films is wrong because it adds up the letters in film titles, which would greatly overstate the catalogue size in any report. ([cell 9, L105](notebook.py#L105), [cell 9, L112](notebook.py#L112))
- The notebook connects to one storage location but reads from another, so results depend on a separate setup and could fail or use unexpected data. ([cell 4, L43](notebook.py#L43), [cell 4, L46](notebook.py#L46), [cell 7, L78](notebook.py#L78))
- It is written for an outdated version of its programming language, so it will not run on current systems without rework, adding cost before results can be refreshed. ([cell 9, L111](notebook.py#L111))
