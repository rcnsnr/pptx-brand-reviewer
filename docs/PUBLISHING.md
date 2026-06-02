# Publishing Guide

This repo is prepared to be published as a public showcase under a new GitHub repository.

## 1. Create the public repository

Create a new empty public repository:

- name: `pptx-brand-reviewer`
- do not auto-create README
- do not auto-create license
- do not auto-create `.gitignore`

## 2. Add the public remote locally

Replace `<PUBLIC_REPO_URL>` with your new GitHub remote:

```bash
git remote add public <PUBLIC_REPO_URL>
```

Verify:

```bash
git remote -v
```

## 3. Review the public-ready worktree

Recommended checks before the first public push:

```bash
git status --short
./scripts/public_showcase_audit.sh
```

## 4. Commit the sanitized showcase branch

Suggested commit:

```bash
git add README.md AGENTS.md docs apps .env.example .gitignore .markdownlintignore
git commit -m "refactor: prepare public showcase package"
```

If you prefer smaller commits, split rename/runtime changes from docs/screenshots.

## 5. Push to the public repository

Recommended first push from a dedicated branch:

```bash
git push public HEAD:main
```

## 6. Configure the GitHub repository page

Recommended description:

> Deterministic-first PPTX brand reviewer built with FastAPI and Next.js.

Recommended topics:

- `pptx`
- `fastapi`
- `nextjs`
- `typescript`
- `python`
- `document-analysis`
- `review-workflow`

See `docs/REPO_METADATA.md` for a copy-ready metadata packet.

## 7. After publish

Recommended quick audit on GitHub:

- README renders correctly
- screenshot paths load
- no private or customer-specific names remain
- no live-demo claim exists
- no secrets or local-only assets are visible
