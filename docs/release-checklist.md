# Release Checklist

Before publishing a release:

- [ ] Run `pytest -v`.
- [ ] Run `pytest --cov=app --cov-report=term-missing`.
- [ ] Run `python -m compileall -q app tests`.
- [ ] Run `pip check`.
- [ ] Build the Docker image.
- [ ] Start the container with a named persistent volume.
- [ ] Verify `/health` reports both API and database readiness.
- [ ] Create test records, restart the container, and verify records remain.
- [ ] Set a unique strong `SECURITY_API_KEY` in the deployment environment.
- [ ] Do not publish `.env`, database files, backups, or local IDE settings.

This checklist does not certify the prototype for production financial use.
