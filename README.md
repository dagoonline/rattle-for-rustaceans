# Rattle for Rustaceans

An unofficial course that teaches [Rattle](https://github.com/anthropics/rattle) to Rust developers. Not affiliated with Anthropic.

Ten modules, from plain Rust to contracts, loop invariants, lemmas and type invariants. Each ends with a starter crate that fails to build until you fix it. All solutions are verified.

**Read the course:** https://dagoonline.github.io/rattle-for-rustaceans/

## Setup

Build the Rattle compiler by following [Getting started](https://github.com/anthropics/rattle/tree/main/rattle#getting-started) in the Rattle repository. The course was verified at commit `3237c1496`. Then clone this repository into its `rattle/` folder as `learn/course`:

```sh
cd rattle
git clone https://github.com/dagoonline/rattle-for-rustaceans.git learn/course
bazel build //learn/course/...   # verifies every solution
```

## Doing the exercises

| Module | Topic | Exercise |
|---|---|---|
| 1 | Rust code in Rattle | `bazel run //learn/course/m01_dialect/starter:m01_starter.dev` |
| 2 | Operators are goals, and types are linear | `bazel run //learn/course/m02_obligations/starter:m02_starter.dev` |
| 3 | Contracts | `bazel run //learn/course/m03_contracts/starter:m03_starter.dev` |
| 4 | Preconditions and callers | `bazel run //learn/course/m04_requires/starter:m04_starter.dev` |
| 5 | Mutable references | `bazel run //learn/course/m05_mut/starter:m05_starter.dev` |
| 6 | Loop invariants and measures | `bazel run //learn/course/m06_loops/starter:m06_starter.dev` |
| 7 | Lemmas by induction | `bazel run //learn/course/m07_lemmas/starter:m07_starter.dev` |
| 8 | Contracts that prove too little | `bazel run //learn/course/m08_pitfalls/starter:m08_starter.dev` (builds as given) |
| 9 | Type invariants and models | `bazel run //learn/course/m09_types/starter:m09_starter.dev` |
| 10 | A program from verified parts | `bazel run //learn/course/m10_capstone` |

Edit the files in a module's `starter/` until its command prints nothing. The solution is the crate at the module's root. `bazel build //learn/course/...` skips the starters, which are tagged `manual`.

To start an exercise over: `cp -r pristine/m03_contracts/starter/. m03_contracts/starter/`

## Layout

- `mNN_*/`: a module's solution crate, with `src/`, `specs/` and `proofs/`.
- `mNN_*/starter/`: its exercise.
- `pristine/`: each starter as first given. The page shows these.
- `index.html`: the course text, served by GitHub Pages. `gen_course.py` rebuilds it from the crates: `python3 -I gen_course.py .`

## Licence

Apache License 2.0, as for Rattle. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
