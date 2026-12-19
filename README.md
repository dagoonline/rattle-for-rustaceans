# Rattle for Rustaceans

An unofficial, hands-on course that teaches [Rattle](https://github.com/anthropics/rattle) to Rust developers. Rattle is Anthropic's research language: Rust-like code with contracts and proofs, checked down to the executable. This course is not from Anthropic.

Ten modules go from plain Rust to contracts, loop invariants, lemmas and type invariants. Each one has a worked example, a starter crate that fails to build, the compiler's real output, hints, and a solution that the compiler has verified.

**Read the course:** open [`course.html`](course.html) in a browser (download it, or clone the repository).

## Setup

You need x86-64 Linux with AVX2, a checkout of [anthropics/rattle](https://github.com/anthropics/rattle), and Bazelisk installed as `bazel`. The course was verified at Rattle commit `3237c1496`.

1. Build the compiler, as Rattle's README says: `./bootstrap.sh` in its `rattle/` folder. It takes about three hours on 12 cores and needs GNU coreutils. On systems where `ls --version` says uutils, put GNU's tools first on `PATH` for the build.
2. Clone this repository **into** that folder as `learn/course`. The name matters, since the build labels are `//learn/course/...`:

   ```sh
   cd rattle   # the folder that holds build/rattle
   git clone https://github.com/dagoonline/rattle-for-rustaceans.git learn/course
   bazel build //learn/course/...   # verifies every solution
   ```

   The first build checks Rattle's logic and standard library: about four minutes and 9 GB of disk, cached after that.

## Doing the exercises

| Module | Topic | Exercise |
|---|---|---|
| 1 | Your Rust already proves safe | `bazel run //learn/course/m01_dialect/starter:m01_starter.dev` |
| 2 | Operators are goals, types are linear | `bazel run //learn/course/m02_obligations/starter:m02_starter.dev` |
| 3 | Contracts and specs | `bazel run //learn/course/m03_contracts/starter:m03_starter.dev` |
| 4 | `requires` and callers | `bazel run //learn/course/m04_requires/starter:m04_starter.dev` |
| 5 | `&mut`: before and after | `bazel run //learn/course/m05_mut/starter:m05_starter.dev` |
| 6 | Loop invariants and measures | `bazel run //learn/course/m06_loops/starter:m06_starter.dev` |
| 7 | Lemmas by induction | `bazel run //learn/course/m07_lemmas/starter:m07_starter.dev` |
| 8 | Contracts that verify and mean nothing | `bazel run //learn/course/m08_pitfalls/starter:m08_starter.dev` (it builds; that is the point) |
| 9 | Types with invariants | `bazel run //learn/course/m09_types/starter:m09_starter.dev` |
| 10 | Capstone | `bazel run //learn/course/m10_capstone` |

Edit the files in a module's `starter/` until its command prints nothing. Each module's solution is the crate at the module's root. `bazel build //learn/course/...` skips the starters, which are tagged `manual`.

To start an exercise over: `cp -r pristine/m03_contracts/starter/. m03_contracts/starter/`

## Layout

- `mNN_*/`: a module's solution crate, with `src/`, `specs/` and `proofs/`.
- `mNN_*/starter/`: its exercise.
- `pristine/`: each starter as first given. The page shows these.
- `course.html`: the course text. `gen_course.py` rebuilds it from the crates: `python3 -I gen_course.py .`

## Licence

Apache License 2.0, as for Rattle. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
