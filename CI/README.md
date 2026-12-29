# CI workflows

GitHub Marketplace does not list an action whose repository contains workflow files, so these
live here instead of `.github/workflows/`.

To verify a release, push a copy of this repository to a second (scratch) repository, move both
`.yml` files into `.github/workflows/` there, and confirm they pass.
