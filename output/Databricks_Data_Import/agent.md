# Databricks Data Import.py: For an AI coding agent

## Invariants

- Keep MOUNT_NAME equal to "my-data", or change every read path with it. The mount uses the variable, but the listing and the log read hard-code /mnt/my-data. ([cell 4, L21](notebook.py#L21), [cell 8, L38](notebook.py#L38), [cell 10, L46](notebook.py#L46))
- Every log line must yield at least 10 tokens when split on single spaces, because the Row reads p[0] to p[9]. A blank or short line raises IndexError when it is evaluated. ([cell 14, L67-L68](notebook.py#L67-L68), [cell 14, L68](notebook.py#L68))
- Keep the secret key URL-encoded with an empty safe set while it is embedded in the mount URI. An unencoded "/" in the key would corrupt the URI. ([cell 4, L19](notebook.py#L19), [cell 6, L29](notebook.py#L29))

## Shared state and ordering

- The mount is persistent state outside the notebook session, and it is created with no existence check. Rerunning cell 6 while /mnt/my-data is mounted raises an error and stops a full run. ([cell 6, L29](notebook.py#L29))
- Do not delete only the key cell, as the note suggests: cell 6 still needs its variables and fails with NameError in a fresh session. Remove or guard the mount cell too. ([cell 2, L8](notebook.py#L8), [cell 6, L29](notebook.py#L29))
- After editing the parser in cell 14, rerun cells 14, 15 and 16 in order. Until cell 15 reruns, the temp table "apachelogs" still points to the old DataFrame. ([cell 14, L68](notebook.py#L68), [cell 15, L73-L74](notebook.py#L73-L74), [cell 16, L79](notebook.py#L79))
- myApacheLogs is lazy and uncached, so count() and take(10) each read from the mount again. A bad path surfaces at count(), not on the textFile line. ([cell 10, L46-L47](notebook.py#L46-L47), [cell 12, L55](notebook.py#L55))

## Risky areas

- A clean run fails in cell 4 on Python 3, where urllib.quote does not exist. Use urllib.parse.quote there. ([cell 4, L16](notebook.py#L16), [cell 4, L19](notebook.py#L19))
- As committed, the credentials are placeholders, so S3 access cannot succeed until they are replaced. Do not paste real keys: load them from a secret scope. ([cell 4, L17-L18](notebook.py#L17-L18), [cell 4, L18](notebook.py#L18))
- Extra spaces inside a field silently shift later columns: a space in the URL puts part of it in protocol and moves responseCode and contentSize. Tokens after p[9] are dropped. ([cell 14, L67](notebook.py#L67), [cell 14, L68](notebook.py#L68))
- All columns are raw strings, including responseCode and contentSize. Cast before numeric sorting or aggregation, and handle "-", which Apache logs can use for an empty size. ([cell 14, L67-L68](notebook.py#L67-L68))
- For standard Apache lines, split leaves delimiters in the values: datetime keeps "[", tmz keeps "]", and method and protocol keep a quote. A filter such as method = 'GET' then matches nothing. ([cell 14, L67-L68](notebook.py#L67-L68))
- The mount uses the legacy s3n scheme, which Hadoop 3 removed. On newer runtimes, check support and move to s3a. ([cell 6, L29](notebook.py#L29))
- Saved outputs can expose personal data: cell 12 returns ten raw log lines and cell 16 returns client IP addresses. Clear outputs before sharing or committing. ([cell 12, L55](notebook.py#L55), [cell 16, L79](notebook.py#L79))

## How to check a change is safe

- Run schemaApacheLogs.count() and compare it with myApacheLogs.count(). The existing take(10) need not evaluate every line, so it can pass while malformed lines remain. ([cell 16, L79](notebook.py#L79))
- Count lines by len(l.split(" ")) before and after a parser change. Inspect lines under 10 tokens, which crash, and lines whose count differs from the expected format, which may be misaligned. ([cell 14, L67](notebook.py#L67))
- Query distinct responseCode values and confirm that each is a three-digit code. Other values reveal shifted columns that the current query, limited to ipaddress and endpoint, does not show. ([cell 14, L68](notebook.py#L68), [cell 16, L79](notebook.py#L79))
- After changing the mount code, run it twice: once unmounted and once mounted. Check dbutils.fs.mounts() for the expected bucket, because an existing mount may point to an old source. ([cell 6, L29](notebook.py#L29))
