# Release Checklist

Before publishing a public GitHub repository or tagged release:

- [ ] Review the README and confirm every claimed feature exists.
- [ ] Run `pytest -v`.
- [ ] Run `pytest --cov=app --cov-report=term-missing`.
- [ ] Run `python -m compileall -q app tests`.
- [ ] Run `pip check`.
- [ ] Build the Docker image.
- [ ] Start the container with a named persistent volume.
- [ ] Verify `/health` reports both API and database readiness.
- [ ] Confirm `.env`, secrets, database files, backups, and IDE settings are absent.
- [ ] Review dependency updates and security advisories.
- [ ] Confirm project limitations and educational disclaimer are visible.

This checklist does not certify the prototype for production financial use.
