# FAILURES.md — سجل الإصدارات الفاشلة

> الشهادة الحية: كل إصدار فشل، السبب، الدليل، وكيف استُعيد.
> التاريخ الشفاف > التاريخ النظيف.

## v3.16.2 — 2026-12-23 — FAILED CI (ModuleNotFoundError)

**Root cause:** `_cmd_orchestrate` in `cli.py` had an unconditional import:
    from azmy.backbone_real.compilers import REGISTRY
`azmy.backbone_real` is a symlink to `~/systems/backbone` — available on
Termux, missing on CI. 3 tests failed: `test_orchestrate_unknown_compiler`,
`test_orchestrate_success`, `test_orchestrate_failure`.

**Evidence:**
- CI 51407667452 (head 3779119): failure — ModuleNotFoundError
- Release Check 51407985551 (head 3779119): failure
- 99 passed, 3 failed, 36 skipped
- --cov=bridge: 100% (138/138) — unaffected
- PyPI: 3.15.0 (unchanged)

**State:** tag v3.16.2 on 3779119 (broken CI). No GitHub release.
**Recovery:** v3.16.3 — try/except around REGISTRY import + fake REGISTRY in test.

---
## v3.16.1 — 2026-12-23 — ❌ بوابة مكسورة (مكرر)

**السبب:** `git add` فشل عند `FAILURES.md` (الملف لم يكن موجوداً) →
`git commit` لم يُنشأ → `git push` لم يُرسل شيئاً →
`git tag v3.16.1` أُنشئ على HEAD القديم `0b277ba` (v3.16.0 المكسور) →
`gh release create v3.16.1` أُنشئ لـ tag المكسور.

**الدليل:**
- CI 51402649849 (head 0b277ba): `failure` (black)
- Release Check 51402667519 (head 0b277ba): `failure` (black)
- Release Check 51405512337 (head 0b277ba, tag v3.16.1): `failure`
- PyPI: 3.15.0 (لم يتغير — `publish-pypi` لم يُنفَّذ)

**الحالة:** tag + release orphaned على commit مكسور. لا يُحذف.
**الاسترداد:** v3.16.2.

---

## v3.16.0 — 2026-12-23 — ❌ بوابة مكسورة

**السبب:** `black --check` فشل على `src/azmy/cli.py` + `tests/test_cli.py`.
- `git tag v3.16.0` قبل CI success (Rule 8).
- `gh release create v3.16.0` قبل Release Check success (Rule 8).
- `pyproject.toml` لم يُرفع إلى 3.16.0.
- `CHANGELOG` لم يُحدَّث.

**الدليل:**
- CI 51402649849 (head 0b277ba): `failure`
- Release Check 51402667519 (head 0b277ba): `failure`
- PyPI: 3.15.0

**الحالة:** orphaned. **الاسترداد:** v3.16.2.

---

## v3.14.0 — 2026-12-23 — ❌ Release فشل (PYTHONPATH مفقود)

> (تُنقل من CHANGELOG إلى هنا في v3.17.0)

- CI `baae7ac`: `failure` (PYTHONPATH missing in subprocess)
- PyPI: blocked by `needs: build-and-verify`
- Recovery: v3.14.1 (`env: PYTHONPATH: src`)

---

## v3.13.2 — 2026-12-23 — ❌ CI فشل (black) — نُشر إلى PyPI!

> (تُنقل من CHANGELOG إلى هنا في v3.17.0)

- CI `57320e8`: `failure` (black)
- PyPI: **نُشر رغم الفشل** (قبل تحصين `needs: build-and-verify` في v3.14.0)
- Recovery: v3.13.3 (black)

---

*آخر تحديث: 2026-12-23 — عند v3.16.2*
