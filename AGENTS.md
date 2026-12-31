# Agent guide

Public repository: a static dashboard for the INACAWO hindcast, published on GitHub Pages.

## Dashboard work (UI, copy, layout)

1. Read [DESIGN.md](DESIGN.md) for direction: identity, palette, type, layout.
2. Load the `antislop` skill and use it as the filter, in During mode. Add `antislop-ui`, `antislop-human`, `antislop-layoutmobile` or `antislop-copywriting` for the part you touch. Source: https://github.com/miqdadbadjuber/anti-slop (4.1.10). Without the skills installed, read `antislop.md` there.
3. Run its Delivery Gate before handing over.

Pages are built by `dashboard/generate.py`. Edit that file, never the output in `dashboard/public/`.
The publisher (`scripts/live/publish.sh`, cron) rebuilds and pushes the output, so do not commit it by hand. The fonts and emblem in `dashboard/public/assets/` are the exception: they are source files.

What the owner has chosen over the skill's defaults is recorded in DESIGN.md (the looping heartbeat on the live dot, square outlined cards). Keep those unless asked.

## Rules for every change

- Never launch, cancel or alter HPC jobs from this repository.
- Never commit credentials, NetCDF output, full logs, or absolute home or scratch paths.
- "Files present" or "Simulated" never means verified or accepted.
- Run `python scripts/validate_data.py` and `pytest -q` before committing.
- CI runs Python 3.11, the server's environment is newer. Check syntax with `/usr/bin/python3.11 -m py_compile` on changed Python files.
- Run `git pull --rebase` first: the publisher pushes about every 15 minutes.
