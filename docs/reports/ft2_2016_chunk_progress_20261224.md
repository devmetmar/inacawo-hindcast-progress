# FT2 2016 chunk progress

**Scan:** 2026-12-24T07:55:40Z
**Claim level:** reported. Not VERIFIED, not ACCEPTED.

Inclusive pad counts (chunk start through next-quarter day 1):

| Chunk | met | real | swan | roms |
|-------|----:|-----:|-----:|-----:|
| Q1 20160101–20160401 (92) | 92 | 12 | 92 | 1 |
| Q2 20160401–20160701 (92) | 92 | 12 | 92 | 0 |
| Q3 20160701–20161001 (93) | 93 | 12 | 93 | 0 |
| Q4 20161001–20170101 (93) | 58 | 0 | 1 | 0 |

Queue: `run_real` (6 R / 3 PD), `run_metgrid` 658259 (4 R / 1 PD), 3 `forcing_parallel` R. SWAN Q1–Q3 complete on disk.

ROMS `make_forcing_main_nobio.py` many days `rc=-9` (SIGKILL) in the chunk log — Q1 ocnG still essentially `20160101` only.

No `CHUNK_FORCING_OK_*`, no `q1_2016` coupler, no `f2016*` run/output/post. Period READY. Task RUNNING. 2015 output kept.
