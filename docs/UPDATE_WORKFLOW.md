# Update Workflow

EasyRealBackend expects custom work to live on a customization branch, by default `easyreal-custom`.

The branch is local by default. It becomes remote only if you push it:

```bash
git push -u origin easyreal-custom
```

The goal is to keep your product/backend work separate from the starter's update branch, usually `develop`.

Recommended customization areas:

- `app/custom/`
- `schemas/`
- `.env`
- reviewed generated files in `app/generated/`

`scripts/update.sh` refuses to run outside Git, refuses to continue with uncommitted changes, fetches latest changes, checks out the customization branch, and merges `origin/develop`. It never force-resets and never discards local work automatically.

If conflicts occur, resolve them normally, run tests, and commit the merge.

Recommended cycle:

```bash
git checkout easyreal-custom
git status
git add .
git commit -m "Save local backend changes"
./scripts/update.sh
./scripts/test_curl.sh
./scripts/test_security.sh
```
