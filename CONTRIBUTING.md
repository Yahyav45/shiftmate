# Contributing to ShiftMate

Thanks for your interest! ShiftMate is intentionally dependency-free
(Python 3 standard library only) — please keep it that way unless there's
a very good reason.

## Getting started

```bash
git clone https://github.com/Yahyav45/shiftmate.git
cd shiftmate
python3 main.py --seed        # dashboard at http://127.0.0.1:8000
python3 -m unittest discover -s tests -v
```

## Guidelines

- Keep business logic in `app/services.py` (or a pure module like
  `app/rotation.py`); `app/server.py` should only handle HTTP.
- Validate all input in `app/validation.py` and raise `ValidationError`
  for bad input — the server maps it to HTTP 400.
- Add or update tests in `tests/` for any behaviour change.
- Keep code readable and lightly commented; small, focused commits.
- Run the full test suite before opening a pull request.

## Reporting issues

Open a GitHub issue with steps to reproduce, expected behaviour, and
your Python version.
