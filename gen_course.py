"""Builds learn/course/course.html from the verified course crates.

Every code block is read from disk, so the page shows exactly what the compiler checked.
Usage: python3 -I gen_course.py <path to rattle/learn/course>
"""
import html
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1])


def read(rel):
    # Starters are shown as first given, from pristine/, not as the learner has edited them.
    src = ROOT / "pristine" / rel if "/starter/" in rel else ROOT / rel
    text = src.read_text()
    lines = [l for l in text.splitlines() if not l.startswith("// Copyright")]
    return "\n".join(lines).strip("\n")


def code(text, label=None):
    head = f'<div class="ch"><span>{html.escape(label)}</span><button class="cp" type="button">Copy</button></div>' if label else '<div class="ch"><span></span><button class="cp" type="button">Copy</button></div>'
    return f'<div class="code">{head}<pre><code>{html.escape(text)}</code></pre></div>'


def out(text, label="What the build prints"):
    return f'<div class="out"><div class="oh">{html.escape(label)}</div><pre><code>{html.escape(text)}</code></pre></div>'


def snippet(path, start, label):
    """The lines of `path` from the one starting with `start` to the next blank line."""
    lines = read(path).splitlines()
    first = start.splitlines()[0]
    i = next(k for k, l in enumerate(lines) if l.startswith(first))
    j = next((k for k in range(i, len(lines)) if not lines[k].strip()), len(lines))
    return code("\n".join(lines[i:j]), label)


def files(paths):
    return "".join(code(read(p), p) for p in paths)


def cmd(text):
    return code(text, "Run from rattle/")


MODULES = [
    {
        "id": "m1", "dir": "m01_dialect", "title": "Your Rust already proves safe",
        "rust": "A `.rs` file is ordinary Rust: overflow and bad indices panic, every type can be dropped.",
        "rattle": "The same file builds in the Rust dialect, and the build proves it memory safe, including the `unsafe` inside the standard library it calls. No contracts, no proofs from you.",
        "body": [
            ("p", "Rattle reads a `.rs` file, or a module with `#![dialect(Rust)]`, as Rust. It desugars it to plain Rattle, so the borrow checker, the logic and the verified backend treat it like any other code. The proof says the program has no undefined behaviour. It does not say it is correct: it may still panic, loop or print the wrong answer."),
            ("files", ["m01_dialect/src/main.rs"]),
            ("cmd", "bazel run //learn/course/m01_dialect"),
            ("out", "5 words, 41 letters, longest: ownership\n[\"OWNERSHIP\", \"BORROWING\"]", "Output"),
        ],
        "exercise": {
            "goal": "See the one difference that the rest of the course builds on: the same out-of-bounds index is a crash at run time in Rust, and a build error in Rattle. Then fix the Rattle version.",
            "steps": [
                "**Rust side.** In `m01_dialect/src/main.rs`, add `println!(\"{}\", words[10]);` at the end of `main` (there are only 5 words). Run `bazel run //learn/course/m01_dialect`. It builds, then prints `panicked at … index out of bounds` and dies with `SIGILL` (exit code 132). This is Rust's behaviour: the check happens at run time, and a panic aborts with no unwinding. Remove the line afterwards.",
                "**Rattle side.** The starter below has the same index in a `.rt` file, which is plain Rattle. Run its `.dev` command: the build refuses it and prints the goal it can't prove, `10 < (length args.words.now)`. Nothing ran; the bug was caught before there was a program.",
                "**Fix it.** Make `tenth` return `0` when there is no tenth element, and run the command again until it prints nothing. The build now proves the index is in bounds, so the executable needs no run-time check.",
            ],
            "cmd": "bazel run //learn/course/m01_dialect/starter:m01_starter.dev",
            "done": "the `.dev` command prints nothing.",
            "starter": ["m01_dialect/starter/src/lib.rt"],
            "errors": "error: `tenth` has goals that its tactic doesn't prove\n --> learn/course/m01_dialect/starter/src/lib.rt:5:1\n    goal in_bounds-words, line 6 : 10 < (length args.words.now)",
            "hints": [
                "The goal says what must be true at the index: `10 < length words`. Make the code check exactly that before it indexes.",
                "`if words.len() > 10 { .. } else { 0 }`. Inside the `if`, the build knows the condition, and the goal follows from it.",
            ],
            "solution": ["m01_dialect/solution/src/lib.rt"],
        },
    },
    {
        "id": "m2", "dir": "m02_obligations", "title": "Operators are goals, and types are linear",
        "rust": "`a + b` panics in debug builds and wraps in release. A value is dropped when it goes out of scope.",
        "rattle": "`a + b` has no run-time check at all: the build must prove it can't overflow. Types are linear unless they are `Drop` or `Copy`: every value must be used up exactly once, never silently dropped.",
        "body": [
            ("p", "In plain Rattle (`.rt` files), `+ - * / % << >>`, `a[i]`, `as` and float operators each create a goal: a fact the build must prove before it accepts the code. The default tactic proves most of them, if the code makes them true. When it can't, the build prints the goal and a counterexample."),
            ("p", "**Linear types.** Rust types are *affine*: a value can be used at most once (a move uses it), and if you never use it, the compiler drops it for you at the end of its scope. Rattle's types are *linear* by default: a value must be used **exactly** once. Letting it go out of scope unused is an error, because nothing would ever release what it holds."),
            ("list", [
                "A value counts as used when you move it somewhere: pass it to a function, return it, store it in another value, or take it apart with a pattern that names every field.",
                "`#[derive(Drop)]` makes a type behave as in Rust: it may go out of scope and is dropped there. `Copy` types (like `u8`) may also be duplicated freely. Generic code that lets a `T` go out of scope needs `T: Drop`.",
                "Reading a field, as `r.value`, copies the `u8` but does not use up `r` itself.",
            ]),
            ("code", "pub struct Reading {\n    pub value: u8,\n}\n\n// Used up by a pattern that names every field: no `Drop` needed.\npub fn take_apart(r: Reading) -> u8 {\n    let Reading { value } = r;\n    value\n}\n\n// Used up by passing it on: returning moves it to the caller.\npub fn pass_on(r: Reading) -> Reading {\n    r\n}", "Two ways to use up a linear value (both build)"),
            ("p", "Linearity is useful for values that must not be forgotten: a transaction that must be committed or rolled back, a lock token that must be returned. The type system then guarantees the code handles them."),
            ("p", "**Reading a counterexample.** In `at known.args.a = 255`, `args.a` is the parameter `a`, and `known.X = v` gives the value of `X` in the counterexample. Here: the goal fails when `a` is 255. Every later module prints values this way."),
            ("p", "**`#[total]`.** From here on most functions carry `#[total]`: the build proves the function never panics and always returns. Total code does no IO. Without it, a plain Rattle function may still panic or loop forever, but can't have undefined behaviour."),
            ("p", "**The proofs folder.** Each crate has a `proofs/Lib.antt`. Until module 6 it is always this file, and you don't edit it. Its last line turns on the default tactic, the automatic prover that tries every goal."),
            ("files", ["m02_obligations/proofs/Lib.antt"]),
        ],
        "exercise": {
            "goal": "Make the crate build without changing the signatures, in two steps.",
            "steps": [
                "**`discard`.** The build first stops on `discard`: `r` goes out of scope unused, and `Reading` is linear. Either let `Reading` be dropped, or use `r` up explicitly; both are shown above.",
                "**`average`.** Then it stops on `average`: `a + b` can overflow. Rewrite the body so that it still returns the floor of `(a + b) / 2` and can't overflow. Nothing checks the result yet (contracts come in module 3), so test yourself: `average(255, 255)` should be 255 and `average(1, 2)` should be 1.",
            ],
            "cmd": "bazel run //learn/course/m02_obligations/starter:m02_starter.dev",
            "done": "the `.dev` command prints nothing, and `average` still computes the floor of the mean.",
            "starter": ["m02_obligations/starter/src/lib.rt"],
            "errors": "error: a value that can't be dropped is lost here; pass it on, or give its type `Drop` by a derive or a bound\n  --> learn/course/m02_obligations/starter/src/lib.rt:15:34\n   |\n15 | pub fn discard(r: Reading) -> u8 {\n   |                                  ^\n\nand, once that is fixed (trimmed):\n\nerror: `average` has goals that its tactic doesn't prove\n    goal overflow_add-result, line …: (args.a + args.b) < (2 ^ 8)\n      -- The hypotheses hold, and the goal fails, … at `known.args.a` = `255`",
            "hints": [
                "`#[derive(Drop)]` on `Reading` gives it Rust's behaviour.",
                "Avoid the sum: halve each number first, then add back what halving lost (`a % 2 + b % 2`). Or widen to `u16`, which can't overflow, and convert back: that final `as u8` is a goal too, and the tactic proves the value fits.",
            ],
            "solution": ["m02_obligations/src/lib.rt"],
            "solution_note": "`average` and `widen_average` are the two answers from the hint.",
        },
    },
    {
        "id": "m3", "dir": "m03_contracts", "title": "A contract says what the function returns",
        "rust": "A signature gives types. What the function computes lives in doc comments and tests.",
        "rattle": "`ensures { .. }` states the result as a mathematical fact, checked for every input. Its vocabulary lives in `specs/`, written in AnTT.",
        "body": [
            ("p", "Here is a function with a contract. `result` is the return value, and `specs.larger` is a definition in this crate's `specs/Lib.antt`:"),
            ("snippet", "m03_contracts/src/lib.rt", "#[total]\npub fn max", "src/lib.rt"),
            ("files", ["m03_contracts/specs/Lib.antt"]),
            ("p", "The text inside a clause is AnTT: it never runs. Numbers are natural numbers (`ℕ`). `≡` is equality, `≤` and `<` compare, `×` is “and”, `→` is “implies”. Functions apply without parentheses or commas: `specs.larger x y` is `specs::larger(x, y)`. In the spec, `abbrev pub` makes the definition visible to clauses and tactics, and `cond (ltb x y) y x` is `if x < y { y } else { x }`."),
            ("p", "`requires { .. }` is the other half: what callers must prove before calling. `clamp` below requires `lo ≤ hi`. Note that `specs.clamp lo hi x` takes its arguments in a different order from `clamp(x, lo, hi)`: a spec is a separate definition, and clauses must match its order."),
            ("p", "**Reading a goal.** In `goal returns, line 15 : ⟦result ≡ specs.clamp lo hi x⟧ where x = args.x, …, result = if-x-lo.value`, the part in `⟦ ⟧` is your clause as written. `where` says what each name stands for. `if-x-lo.value` is the value of the `if x < lo` expression, which is what the function returns."),
        ],
        "exercise": {
            "goal": "Fix the bug in `clamp` from its counterexample, then give it a second clause.",
            "steps": [
                "Run the command. Read the counterexample's values for `x`, `lo` and `hi`, and what the spec and the body each give. Fix the body.",
                "Add a second clause below the first: `ensures in_range { .. }`, saying that `result` lies between `lo` and `hi` inclusive. `in_range` is a name you choose; in the output this goal will be called `returns-clause-in_range`.",
            ],
            "cmd": "bazel run //learn/course/m03_contracts/starter:m03_starter.dev",
            "done": "the `.dev` command prints nothing with both clauses in place.",
            "starter": ["m03_contracts/starter/src/lib.rt"],
            "errors": "error: `clamp` has goals that its tactic doesn't prove\n --> learn/course/m03_contracts/starter/src/lib.rt:5:1\n      requires : ⟦lo ≤ hi⟧ where lo = args.lo, hi = args.hi\n      …\n    goal returns, line 15 : ⟦result ≡ specs.clamp lo hi x⟧ where x = args.x, lo = args.lo, hi = args.hi, result = if-x-lo.value\n      -- The hypotheses hold, and the goal fails, … at `Rattle.m03_starter.specs.clamp known.args.lo known.args.hi known.args.x` = `0`, `known.if-x-lo.value` = `2`, `known.args.x` = `2`\n      -- … `known.args.lo` = `0`\n      -- `known.args.hi` = `0`, …",
            "hints": [
                "The values are `x = 2`, `lo = 0`, `hi = 0`. The spec says `0`; the body returned `2`. Which branch did it take, and what should that branch return?",
                "“Between, inclusive” is two comparisons joined by `×`, each in parentheses.",
            ],
            "solution": ["m03_contracts/src/lib.rt"],
        },
    },
    {
        "id": "m4", "dir": "m04_requires", "title": "`requires` moves the check to the caller",
        "rust": "`xs[i]` checks bounds at run time. `get_unchecked` skips the check and makes you promise, in `unsafe`.",
        "rattle": "`xs[i]` is a goal. Put `requires { i < length xs.now }` on the function, and every caller must prove it at compile time. Nothing is checked at run time.",
        "body": [
            ("p", "Three new pieces appear in the starter. `#![targets(\"x86_64-linux\")]` says `usize` is 64 bits, which removes goals that would have to hold on a 32-bit target. For a shared reference, `xs.now` is the value it points to: here, the slice as a list. In clauses, `length l` is a list's length, and `item_at l i` is `Some` of the element at index `i`, or `None` past the end; the `ghost { .. }` line imports `item_at` for clauses only."),
            ("p", "A caller never sees a callee's body, only its contract. So once `get` has a `requires`, every caller must prove it from what it knows at the call, for example from an `if` around the call."),
        ],
        "exercise": {
            "goal": "Give `get` the precondition it needs, then make `first_or` meet it.",
            "steps": [
                "Run the command: `get` fails on the index. Add a `requires` clause to `get` so that the index goal follows from it.",
                "Run again: now `first_or` fails, because it calls `get(xs, 0)` without knowing that `xs` is non-empty. Fix the caller, not `get`: `first_or`'s contract says to return `default` for an empty slice.",
            ],
            "cmd": "bazel run //learn/course/m04_requires/starter:m04_starter.dev",
            "done": "the `.dev` command prints nothing, and `get` still has no run-time check.",
            "starter": ["m04_requires/starter/src/lib.rt"],
            "errors": "error: `get` has goals that its tactic doesn't prove\n --> learn/course/m04_requires/starter/src/lib.rt:9:1\n    goal in_bounds-xs, line 12 : args.i < (length args.xs.now)",
            "hints": [
                "The goal is already the fact you need. Write it as a `requires`, using the parameter names (without the `args.` prefix).",
                "In `first_or`, test `xs.len() > 0` before calling `get`.",
            ],
            "solution": ["m04_requires/src/lib.rt"],
        },
    },
    {
        "id": "m5", "dir": "m05_mut", "title": "`&mut` has a before and an after",
        "rust": "`&mut T` lets you change a value; the type says nothing about how.",
        "rattle": "In a clause, `x.old` is the value on entry and `x.new` the value when the borrow ends. A contract on `&mut` describes the change.",
        "body": [
            ("p", "The borrow checker already rules out aliasing, so the logic can treat each `&mut` as a pair of values, before and after. This is why most safe code proves without any reasoning about memory. Raw pointers are where that stops: they need hand-written proofs (`docs/BY_HAND.md`)."),
        ],
        "exercise": {
            "goal": "Fix `swap`, then make `bump` stop at 255 and give it a contract.",
            "steps": [
                "`swap` has a contract and a buggy body. The goal shows which half of the contract fails. Fix the body.",
                "`bump` overflows at 255. Change it to leave 255 unchanged, then add an `ensures` that states `c.new` in terms of `c.old`.",
            ],
            "cmd": "bazel run //learn/course/m05_mut/starter:m05_starter.dev",
            "done": "the `.dev` command prints nothing, and `bump` has an `ensures`.",
            "starter": ["m05_mut/starter/src/lib.rt"],
            "errors": "error: `swap` has goals that its tactic doesn't prove\n --> learn/course/m05_mut/starter/src/lib.rt:7:1\n    goal returns, line 11 : ⟦(a.new ≡ b.old) × (b.new ≡ a.old)⟧ where a = args.a, b = args.b\nerror: `bump` has goals that its tactic doesn't prove\n  --> learn/course/m05_mut/starter/src/lib.rt:15:1\n    goal overflow_add-c, line 16 : (args.c.old + 1) < (2 ^ 8)",
            "hints": [
                "After `*a = *b;` the old value of `a` is gone, so `*b = *a;` copies `b` back. Keep `a`'s value in a local first.",
                "Guard the increment with an `if`. Clauses have a built-in `min`, applied as `min x y`: `c.new` is the smaller of `c.old + 1` and 255.",
            ],
            "solution": ["m05_mut/src/lib.rt"],
        },
    },
    {
        "id": "m6", "dir": "m06_loops", "title": "Every loop states what it keeps true",
        "rust": "A loop is correct if the tests say so.",
        "rattle": "Each loop gets an invariant: a fact true at the start of every round. In a `#[total]` function, a `while` or `loop` also needs a measure, a number that shrinks every round, so the loop provably ends. A `for` over a slice doesn't. Both go in `proofs/Invariants.antt`; the code doesn't change.",
        "body": [
            ("p", "This is the first module where you write proofs. The code and its contracts are in `src/lib.rt`; the spec they use is in `specs/Lib.antt`. In the spec, a function is defined by cases on the list: `[]` is the empty list, and `x ∷ rest` is a list whose first element is `x` (Rust's `[x, rest @ ..]`). `eqb x key` is `x == key`."),
            ("files", ["m06_loops/starter/src/lib.rt", "m06_loops/specs/Lib.antt"]),
            ("p", "**The invariants file.** Read the starter's `proofs/Invariants.antt` below with this key:"),
            ("list", [
                "The header and the import block are boilerplate: copy them as they are.",
                "`abbrev pub count_equal {𝓁} : count_equal-given {𝓁, _}` declares the invariants for the function `count_equal`. Its type, `count_equal-given`, is generated by the build. `{𝓁}` is boilerplate too.",
                "`record { loop-x = ..; }` has one field per loop. A loop is named after its `for` variable, or the first variable in its condition: `loop-x`, `loop-i`. A `while` loop's measure is a second field, `loop-i-measure`.",
                "`λ now. P` is a closure: `now` is the loop's state at the start of a round, and `P` is the fact. `now.count` is the variable `count`. `now.x-iterator` is the list the `for` has left. A `&` parameter is `now.xs.now` in an invariant, but `now.xs` in a measure.",
                "`(j : ℕ) → P` means “for every natural number `j`, `P`”. `≢` is “not equal”.",
                "The loop keeps only what the invariant says. Any fact the code after the loop needs, or the body needs to avoid overflow, must be in it.",
            ]),
            ("files", ["m06_loops/starter/proofs/Invariants.antt"]),
        ],
        "exercise": {
            "goal": "The code and contracts are right; fix the proofs. There are three steps, and each error appears once the previous one is fixed.",
            "steps": [
                "**`count_equal`** (in `proofs/Invariants.antt`): the invariant says nothing that bounds `count`, so `count += 1` might overflow. Add a second fact to `loop-x`, joined with `×`, that bounds `now.count`.",
                "**`find`** (same file): add the missing field `loop-i-measure`: a number that decreases every round and can't go below zero.",
                "**`ensures miss`** (in `proofs/Lib.antt`, shown below): one goal is left that the default tactic can't prove alone. The output prints the declaration to paste. Write its proof there: see hint 3.",
            ],
            "cmd": "bazel run //learn/course/m06_loops/starter:m06_starter.dev",
            "done": "the `.dev` command prints nothing.",
            "starter": ["m06_loops/starter/proofs/Lib.antt"],
            "errors": "error: missing field(s) of `find-given`: loop-i-measure\n  --> learn/course/m06_loops/starter/proofs/Invariants.antt:27:8\nerror: `count_equal` has goals that its tactic doesn't prove\n  --> learn/course/m06_loops/starter/src/lib.rt:11:1\n    goal overflow_add-count, line 17 : (loop-x.count + 1) < (address_space target)\n\nand, once both are fixed:\n\nerror: `find` has goals that its tactic doesn't prove\n    goal returns-clause-miss, line 36 : ⟦result ≡ None → (i : ℕ) → item_at xs.now i ≢ Some key⟧ …\n    otherwise answer each goal in proofs/, like this:\n      pub find-returns-clause-miss {𝓁} : find-returns-clause-miss-goal {𝓁}",
            "hints": [
                "`address_space target` is the size of the address space, `usize::MAX + 1` on x86-64. `count` grows by at most one per element, so `now.count + length now.x-iterator ≤ length now.xs.now` bounds it.",
                "Distance to the end: `loop-i-measure = λ now. length now.xs - now.i;` (in a measure, `now.xs` has no `.now`).",
                "Goal types live in a generated module named after your crate: `Rattle.<crate>.crate.needs`, where `<crate>` is the Bazel target name, here `m06_starter`. Add `from Rattle.m06_starter.crate.needs use find-returns-clause-miss-goal` to the imports. Then write `pub find-returns-clause-miss {𝓁} : find-returns-clause-miss-goal {𝓁}` and its proof, `find-returns-clause-miss known _ i found = grind (elements, known.loop-i.invariant i)`. The proof is a function: `known` holds the facts at that point, `i` is the index from the clause, and `grind` searches for a proof using the facts you hand it. The default tactic can't guess which index to use the invariant at, so you pass `known.loop-i.invariant i` yourself.",
            ],
            "solution": ["m06_loops/proofs/Invariants.antt", "m06_loops/proofs/Lib.antt"],
            "solution_note": "The solution crate is named `m06_loops`, so its import reads `Rattle.m06_loops.crate.needs`. In the starter, use `m06_starter`.",
        },
    },
    {
        "id": "m7", "dir": "m07_lemmas", "title": "Tactics don't do induction; you write the lemma",
        "rust": "You call a library function and trust its docs.",
        "rattle": "You call module 6's `count_equal` and get exactly its `ensures`, never its body. When the goal is a fact about a recursive spec, you prove that fact once, by induction, and hand it to the tactic.",
        "body": [
            ("p", "This crate depends on the module 6 solution crate (`//learn/course/m06_loops`, not your starter) and calls `count_equal` twice. Its contract talks about `occurrences key (a ++ b)`, where `++` joins two lists. The tactic knows each call's result, but connecting them needs a fact about `occurrences` over `++`. That fact holds for every list, so it needs induction, which tactics don't do."),
            ("p", "**A lemma** is a named, proved fact. Its type is the statement; its definition is the proof. Proving by induction on a list means one clause per shape of the list: the empty list, and `x ∷ xs` with a recursive call on the shorter `xs`. That recursive call is the induction hypothesis. Here is a complete one, verified in the solution crate:"),
            ("snippet", "m07_lemmas/proofs/Lib.antt", "-- A worked example", "proofs/Lib.antt"),
            ("p", "**A rule set** is the list of facts the default tactic may use: `pub ruleset default_tactic = (auto, ..)`, where `auto` is the standard one. Adding a lemma to it lets the tactic use it on every goal."),
        ],
        "exercise": {
            "goal": "State and prove the two lemmas that the two goals need, and add both to the rule set.",
            "steps": [
                "**`returns`** needs a fact relating `occurrences key (xs ++ ys)` to `occurrences key xs` and `occurrences key ys`. State it as a lemma in `proofs/Lib.antt`, prove it like `length-append`, and add it to the rule set.",
                "**`overflow_add-result`** needs to know that each count is small. State a lemma bounding `occurrences key xs` by `length xs`, prove it the same way, and add it too.",
            ],
            "cmd": "bazel run //learn/course/m07_lemmas/starter:m07_starter.dev",
            "done": "the `.dev` command prints nothing.",
            "starter": ["m07_lemmas/starter/src/lib.rt", "m07_lemmas/starter/proofs/Lib.antt"],
            "errors": "error: `count_in_both` has goals that its tactic doesn't prove\n  --> learn/course/m07_lemmas/starter/src/lib.rt:10:1\n    goal overflow_add-result, line 13 : (count_equal.result + count_equal-2.result) < (address_space target)\n    goal returns, line 13 : ⟦result ≡ specs.occurrences key (a.now ++ b.now)⟧ where a = args.a, b = args.b, key = args.key, result = count_equal.result + count_equal-2.result",
            "hints": [
                "The first statement: `(key : ℕ) (xs ys : List ℕ) → occurrences key (xs ++ ys) ≡ occurrences key xs + occurrences key ys`.",
                "The second uses `≤` in place of `≡`. With it, the tactic can bound each count by its slice's length, which it already knows is far below `usize::MAX`.",
                "Both proofs have the same two clauses as `length-append`, with `key` as an extra first argument: `lemma _ [] .. = grind`, and `lemma key (x ∷ xs) .. = grind (lemma key xs ..)`, where `..` stands for the remaining arguments, if any.",
            ],
            "solution": ["m07_lemmas/proofs/Lib.antt"],
        },
    },
    {
        "id": "m8", "dir": "m08_pitfalls", "title": "A contract can verify and mean nothing",
        "rust": "A test that asserts too little passes and proves little.",
        "rattle": "The same is true of a contract, and the build gives no warning. Proofs can't cheat, so the contracts and specs are what a person has to review.",
        "body": [
            ("p", "This is the most important module. The starter **builds**, and every function in it is wrong. The traps are real and documented in `docs/THREAT_MODEL_DETAILS.md`."),
            ("p", "One new piece of syntax: `elim x [ pattern ↦ P | pattern ↦ Q ]` is `match` inside a clause. In clauses, your crate's own constants are under `types.`, as in `types.LIMIT`."),
            ("list", [
                "**A constant in a pattern binds a variable.** In Rust, `Some(LIMIT)` in a pattern compares against the constant. In a clause, `Some LIMIT` binds a new variable named `LIMIT` and matches any `Some`.",
                "**`-` stops at 0.** Clause numbers are natural numbers, so `a - b` is 0 whenever `b > a`.",
                "**A clause can be true of every result.** `result ≤ 255` holds for any `u8`, so it says nothing.",
            ]),
            ("p", "The habit that catches all three: after a contract proves, break the body on purpose and check that the build refuses it."),
        ],
        "exercise": {
            "goal": "For each function, make the contract say what its doc comment says. Then fix the body.",
            "steps": [
                "Pick a function. Read its doc comment and find which trap its contract falls into.",
                "Rewrite the contract, and run the command. It must now **fail** on the buggy body, with a counterexample. If it still passes, the contract is still too weak.",
                "Only then fix the body, and run the command until it prints nothing.",
            ],
            "cmd": "bazel run //learn/course/m08_pitfalls/starter:m08_starter.dev",
            "done": "each contract says what its doc comment says, the build failed on each buggy body, and it passes with the fixed ones.",
            "starter": ["m08_pitfalls/starter/src/lib.rt"],
            "errors": "INFO: Build completed successfully\n\nand, with contracts that say what the doc comments say (trimmed):\n\nerror: `cap` has goals that its tactic doesn't prove\n      -- … at `known.args.x` = `11`, `known.if-x-ge10.value` = `std.Option.some 11`\nerror: `distance` has goals that its tactic doesn't prove\nerror: `half_up` has goals that its tactic doesn't prove",
            "errors_label": "What the build prints: nothing wrong, at first",
            "hints": [
                "`cap`: bind a variable and compare it: `Some v ↦ (v ≡ types.LIMIT) × ..`.",
                "`distance`: `max a b - min a b` never goes below zero.",
                "`half_up`: state the value: `result ≡ (x + 1) / 2`.",
            ],
            "solution": ["m08_pitfalls/src/lib.rt"],
        },
    },
    {
        "id": "m9", "dir": "m09_types", "title": "Types can carry invariants",
        "rust": "A private field and careful methods keep a type valid, by convention.",
        "rattle": "A `ghost` field states the invariant. Every method that changes the value must prove it again, and every method can assume it. A `Model` says what the type means in contracts.",
        "body": [
            ("p", "`ghost even: { n % 2 ≡ 0 }` exists only in proofs: it is the fact that every `Even` satisfies. `impl Model for Even` says what contracts see. `ghost Value = { ℕ };` says an `Even` is seen as a natural number, and `ghost Even = { λ n. n };` says how to compute that number from the struct's fields (`λ n. n` is the closure `|n| n`). That is why `new` can say `result ≡ 0`, and why `self.old` and `self.new` are numbers."),
            ("p", "In errors, `fields_of-self.n` is the struct's raw field `n`, as opposed to its model."),
        ],
        "exercise": {
            "goal": "Replace `bump`, which breaks the invariant, with an `add_two` that keeps it. Then strengthen `get`'s contract.",
            "steps": [
                "Run the command and read why `bump` can't be proved: no contract can fix it, because `0 + 1` is odd. The API has to change.",
                "Replace `bump` with `pub fn add_two(&mut self)`. Give it `bump`'s two clauses with 2 in place of 1. Module 10 calls it with exactly that contract.",
                "Add the clause `ensures even { result % 2 ≡ 0 }` to `get`. (`even` is only the clause's label.) Then ask yourself why it proves with no work from you.",
            ],
            "cmd": "bazel run //learn/course/m09_types/starter:m09_starter.dev",
            "done": "the `.dev` command prints nothing, with `add_two` in place of `bump` and the new clause on `get`.",
            "starter": ["m09_types/starter/src/lib.rt"],
            "errors": "error: `impl-Even-bump` has goals that its tactic doesn't prove\n  --> learn/course/m09_types/starter/src/lib.rt:34:5\n    goal invariant_of-self, line 38 : Even-invariant-Even-as-written (fields_of-self.n + 1)\n      -- at `Prim.Native.Nat.◌%◌ (Prim.Native.Nat.◌+◌ known.fields_of-self.n 1) 2` = `1`, `known.fields_of-self.n` = `0`",
            "hints": [
                "`add_two` needs `requires { self.old + 2 < 256 }` so that `self.n += 2` can't overflow, and `ensures { self.new ≡ self.old + 2 }`.",
                "Why `ensures even` is free: a method that takes `&self` may assume the invariant of its `self`.",
            ],
            "solution": ["m09_types/src/lib.rt"],
        },
    },
    {
        "id": "m10", "dir": "m10_capstone", "title": "Capstone: plain Rust on top, proved code below",
        "rust": "A binary calls libraries and trusts them.",
        "rattle": "A Rust-dialect `main` does the IO and calls the solution crates of modules 6, 7 and 9. Their contracts still apply: a call into one creates goals even from a `.rs` file.",
        "body": [
            ("files", ["m10_capstone/BUILD.bazel", "m10_capstone/src/main.rs"]),
            ("p", "The first build of this crate failed. `add_two` has a `requires`, and `main` had to show it:"),
            ("out", "error: `main` has goals that proofs/ doesn't answer\n --> learn/course/m10_capstone/src/main.rs:8:1\n    goal add_two-requires, line 21 : ⟦self.old + 2 < 256⟧ where self = { old = new-e.result; new = borrow-add_two.new; }\n    goal add_two-2-requires, line 22 : ⟦self.old + 2 < 256⟧ where self = { old = borrow-add_two.new; new = borrow-add_two-2.new; }"),
            ("p", "A `proofs/Lib.antt` with the default tactic settles them, since `Even::new` ensures 0 and each `add_two` ensures +2:"),
            ("files", ["m10_capstone/proofs/Lib.antt"]),
            ("cmd", "bazel run //learn/course/m10_capstone"),
            ("out", "3 appears 3 times in the morning\n3 appears 4 times all day\nfirst 9 is at index 3\neven number: 4", "Output"),
        ],
        "exercise": {
            "goal": "Three independent extensions. Each is done when `bazel run //learn/course/m10_capstone` builds and runs.",
            "steps": [
                "**Too many calls.** Call `e.add_two()` 200 times in a `for` loop. The build refuses it. Explain why no proof could ever make it pass. (Hint: what is `2 × 200`?)",
                "**A new verified function.** Add `count_greater(xs: &[u32], limit: u32) -> usize` to the module 6 crate, `learn/course/m06_loops/`: its code in `src/lib.rt`, a spec in `specs/Lib.antt` modelled on `occurrences`, and an invariant in `proofs/Invariants.antt` modelled on `count_equal`. Then call it from `main`.",
                "**Your own program.** Port a small Rust program of yours into `src/main.rs`. Then move one function into a new verified crate: copy a module's folder (say `m03_contracts/`), rename the target in its `BUILD.bazel`, add `visibility = [\"//visibility:public\"]` to it, and add its label to this binary's `deps`.",
            ],
        },
    },
]


def inline(text):
    """Escape, then turn `x` into <code>x</code>."""
    def bold(s):
        return "".join(f"<b>{q}</b>" if j % 2 else q for j, q in enumerate(s.split("**")))

    parts = html.escape(text).split("`")
    return "".join(f"<code>{p}</code>" if i % 2 else bold(p) for i, p in enumerate(parts))


def module_html(n, m):
    blocks = []
    for kind, *rest in m["body"]:
        if kind == "p":
            blocks.append(f"<p>{inline(rest[0])}</p>")
        elif kind == "files":
            blocks.append(files(rest[0]))
        elif kind == "cmd":
            blocks.append(cmd(rest[0]))
        elif kind == "out":
            blocks.append(out(*rest))
        elif kind == "code":
            blocks.append(code(*rest))
        elif kind == "snippet":
            blocks.append(snippet(*rest))
        elif kind == "list":
            blocks.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in rest[0]) + "</ul>")
    ex = m["exercise"]
    exb = [f'<h3>Exercise {n}</h3><p class="goal">{inline(ex["goal"])}</p>']
    if "steps" in ex:
        exb.append("<ol>" + "".join(f"<li>{inline(s)}</li>" for s in ex["steps"]) + "</ol>")
    if "cmd" in ex:
        exb.append(cmd(ex["cmd"]))
        if "done" in ex:
            exb.append(f'<p class="done"><b>Done when</b> {inline(ex["done"])}</p>')
    if "starter" in ex:
        exb.append(files(ex["starter"]))
    if "errors" in ex:
        exb.append(out(ex["errors"], ex.get("errors_label", "What the build prints")))
    if "hints" in ex:
        exb.append("<details><summary>Hints</summary><ul>" + "".join(f"<li>{inline(h)}</li>" for h in ex["hints"]) + "</ul></details>")
    if "solution" in ex:
        note = f'<p class="note">{inline(ex["solution_note"])}</p>' if "solution_note" in ex else ""
        exb.append(f'<details><summary>Solution, as verified in <code>learn/course/{m["dir"]}/</code></summary>{note}{files(ex["solution"])}</details>')
    return f'''<section class="band mod" id="{m["id"]}">
<div class="wrap">
<div class="num">Module {n}</div>
<h2>{inline(m["title"])}</h2>
<div class="vs"><div><b>In Rust</b><p>{inline(m["rust"])}</p></div><div><b>In Rattle</b><p>{inline(m["rattle"])}</p></div></div>
{"".join(blocks)}
<div class="ex">{"".join(exb)}</div>
</div>
</section>'''


steps = "".join(
    f'<a class="step" href="#{m["id"]}" style="--h:{20 + i * 8}%"><span class="sn">{i + 1}</span><span class="st">{inline(m["title"])}</span></a>'
    for i, m in enumerate(MODULES)
)
links = "".join(f'<a href="#{m["id"]}">{i + 1}</a>' for i, m in enumerate(MODULES))
body = "\n".join(module_html(i + 1, m) for i, m in enumerate(MODULES))

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rattle for Rust developers</title>
<meta name="claude:search" content="A step-by-step course that teaches Rattle, a verified Rust-like language, to Rust developers. Ten modules go from plain Rust to contracts, loop invariants, lemmas and type invariants, each with a worked example, a failing starter exercise, the real compiler output, hints and a verified solution. Dark page with a rising staircase of modules.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;500&family=Inter:wght@400;600&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:dark;--bg:#1a0f1f;--ink:#fff;--soft:#d9cfe3;--dusk:#8f7aa8;--rose:#ff8fa3;--panel:#241628;--line:#3a2840}}
:root[data-theme=light],:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
html{{scroll-padding-top:64px;scroll-behavior:smooth}}
@media (prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,system-ui,sans-serif;overflow-x:clip}}
.band{{padding-block:clamp(28px,4vw,64px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}}
.wrap{{max-width:1040px;margin:0 auto}}
h1,h2{{font-family:"Inter Tight",Inter,sans-serif;font-weight:300;line-height:1.05;margin:0 0 16px}}
h1{{font-size:clamp(34px,5vw,52px)}}
h2{{font-size:clamp(28px,3.6vw,40px)}}
h3{{font:500 20px/1.2 "Inter Tight",Inter,sans-serif;margin:0 0 8px;color:var(--rose)}}
p,li{{max-width:70ch;color:var(--soft)}}
a{{color:var(--rose)}}
code{{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:.88em;overflow-wrap:anywhere}}
p code,li code,summary code,.vs code{{background:#2e1d33;padding:1px 5px;border-radius:4px;color:#fff}}
.hero{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:clamp(24px,4vw,56px);align-items:end}}
@media(max-width:820px){{.hero{{grid-template-columns:minmax(0,1fr)}}}}
.lede{{font-size:18px;color:var(--soft)}}
.stairs{{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:6px;align-items:end;height:clamp(260px,42vh,420px)}}
.step{{height:var(--h);background:linear-gradient(180deg,#3b2547,#2a1a31);border-top:3px solid var(--dusk);border-radius:6px 6px 0 0;display:flex;flex-direction:column;justify-content:space-between;padding:8px 6px;text-decoration:none;color:#fff;transition:background .2s}}
.step:hover,.step:focus-visible{{background:linear-gradient(180deg,#5a3550,#3b2547);border-top-color:var(--rose);outline:none}}
.step:last-child{{border-top-color:var(--rose)}}
.sn{{font:500 22px "Inter Tight",sans-serif}}
.st{{font-size:13px;line-height:1.25;color:var(--soft);writing-mode:vertical-rl;transform:rotate(180deg);max-height:100%;overflow:hidden}}
.ends{{display:flex;justify-content:space-between;font-size:14px;color:var(--dusk);margin-top:8px}}
.ends b{{color:var(--rose);font-weight:600}}
nav.toc{{position:sticky;top:0;z-index:5;background:rgba(26,15,31,.94);backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}}
nav .scroll{{display:flex;gap:4px;align-items:center;max-width:1040px;margin:0 auto;padding:8px 0}}
nav a{{flex:none;min-width:44px;min-height:44px;display:grid;place-items:center;text-decoration:none;color:var(--soft);border-radius:8px;font-weight:600}}
nav a:hover,nav a:focus-visible{{background:var(--panel);color:#fff;outline:2px solid var(--rose)}}
nav .lbl{{flex:none;color:var(--dusk);font-size:14px;padding-right:8px}}
.setup{{background:var(--panel)}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:24px}}
.mod{{border-top:1px solid var(--line)}}
.num{{color:var(--dusk);font-size:14px;margin-bottom:4px}}
.vs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:12px;margin:8px 0 20px}}
.vs>div{{background:var(--panel);border-radius:10px;padding:14px 16px}}
.vs>div:last-child{{box-shadow:inset 3px 0 0 var(--rose)}}
.vs b{{display:block;font-size:14px;color:var(--dusk);font-weight:600}}
.vs p{{margin:4px 0 0}}
.code,.out{{margin:14px 0;border-radius:10px;overflow:hidden;border:1px solid var(--line)}}
.ch,.oh{{display:flex;justify-content:space-between;align-items:center;gap:8px;background:#2a1a30;padding:4px 6px 4px 12px;font-size:13px;color:var(--dusk)}}
.oh{{background:#3a1d2a;color:var(--rose);padding:8px 12px}}
pre{{margin:0;padding:14px 16px;overflow-x:auto;background:#140b18;line-height:1.5}}
pre code{{font-size:13.5px;color:#f3edf7;overflow-wrap:normal;white-space:pre}}
.out pre{{background:#1d0d16}}
.out pre code{{color:#ffd5dd}}
.cp{{font:600 13px Inter,sans-serif;color:#fff;background:transparent;border:1px solid var(--line);border-radius:6px;min-height:36px;min-width:64px;cursor:pointer}}
.cp:hover,.cp:focus-visible{{border-color:var(--rose);outline:none}}
.ex{{background:var(--panel);border-radius:14px;padding:clamp(16px,2.5vw,28px);margin-top:28px}}
.goal{{font-size:18px;color:#fff;margin-top:0}}
.note{{font-size:14px;color:var(--dusk)}}
.done{{background:#2e1d33;border-radius:8px;padding:10px 14px;color:#fff}}
.done b{{color:var(--rose)}}
details{{margin:12px 0;border:1px solid var(--line);border-radius:10px;padding:0 14px;background:#1f1224}}
summary{{cursor:pointer;min-height:44px;display:flex;align-items:center;font-weight:600;color:#fff}}
summary:focus-visible{{outline:2px solid var(--rose);border-radius:6px}}
details[open]{{padding-bottom:12px}}
.end{{background:var(--panel)}}
table{{border-collapse:collapse;width:100%;font-size:15px}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top;color:var(--soft)}}
th{{color:var(--dusk);font-weight:600}}
td:first-child{{color:#fff}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--dusk)}}.st{{display:none}}}}
</style>
<script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script>
</head>
<body>
<header class="band">
<div class="wrap hero">
<div>
<h1>Rattle for Rust developers, in ten crates</h1>
<p class="lede">Each module adds one idea to the Rust you know. You get a worked example, a starter crate that fails, the compiler's real output, hints, and a solution that the compiler has verified.</p>
<p>An unofficial course, not from Anthropic. Every example was built with a Rattle compiler bootstrapped from source. The crates are at <a href="https://github.com/dagoonline/rattle-for-rustaceans">github.com/dagoonline/rattle-for-rustaceans</a>.</p>
</div>
<div>
<div class="stairs" aria-label="The ten modules">{steps}</div>
<div class="ends"><span>Plain Rust</span><b>Proved program</b></div>
</div>
</div>
</header>
<nav class="toc" aria-label="Modules"><div class="scroll band" style="padding-block:0"><span class="lbl">Modules</span><a href="#setup">Setup</a>{links}<a href="#next">Next</a></div></nav>
<section class="band setup" id="setup">
<div class="wrap">
<h2>Set up once, then loop in seconds</h2>
<div class="cols">
<div>
<p>You need x86-64 Linux with AVX2, and a checkout of <a href="https://github.com/anthropics/rattle">anthropics/rattle</a>. The course was verified at commit <code>3237c14</code>. Build the compiler with <code>./bootstrap.sh</code> in its <code>rattle/</code> folder. That takes about three hours on 12 cores and needs GNU coreutils: on systems where <code>ls --version</code> says uutils, put GNU's tools first on <code>PATH</code>. Install Bazelisk as <code>bazel</code>. The first build of a course crate then checks the logic and standard library: about four minutes and 9&nbsp;GB of disk, cached after that.</p>
<p>Then clone the exercises into the checkout. The folder name matters, because the build labels are <code>//learn/course/...</code>:</p>
{code("cd rattle   # the rattle/ folder inside your checkout, next to build/" + chr(10) + "git clone https://github.com/dagoonline/rattle-for-rustaceans.git learn/course" + chr(10) + "bazel build //learn/course/...   # verifies every solution", "Get the exercises")}
<p><b>AnTT</b> is the proof language that ships with Rattle: specs and proofs are written in it, and its checker verifies them. A crate keeps code, specs and proofs apart. To learn what a crate promises, you read the contracts in <code>src/</code> and the definitions in <code>specs/</code>. You never have to read its <code>proofs/</code>, since the build checks them; you will write some from module 6 on.</p>
</div>
<div>
<table class="stack"><thead><tr><th>Path</th><th>Holds</th></tr></thead><tbody>
<tr><td><code>src/</code></td><td>Code and contracts, <code>.rt</code> (or <code>.rs</code> for the Rust dialect)</td></tr>
<tr><td><code>specs/</code></td><td>AnTT definitions that contracts use</td></tr>
<tr><td><code>proofs/</code></td><td>AnTT proofs, invariants and lemmas</td></tr>
<tr><td><code>BUILD.bazel</code></td><td>A <code>rattle_library</code> or <code>rattle_binary</code></td></tr>
</tbody></table>
</div>
</div>
{cmd("bazel build //learn/course/...                                  # every solution, fully verified" + chr(10) + "bazel run //learn/course/m03_contracts/starter:m03_starter.dev    # one exercise, fast recheck" + chr(10) + "bazel build //learn/course/m03_contracts/starter:m03_starter      # the same, with a full verdict")}
<p><b>Each exercise</b> is a starter crate that fails to build. Run its <code>.dev</code> command, which rechecks only what changed, in about a second. Read the first error, fix the starter's files, and run again. An exercise is done when the command prints nothing; for a full verdict, run <code>bazel build</code> on the same label without <code>.dev</code>, as in the last line above.</p>
<p><b>A goal</b> is a fact the build must prove before it accepts the code. A <b>tactic</b> is the automatic prover that tries to prove it. When it can't, the build prints the goal, what it knew, and often a counterexample: values for which the goal is false. Module 2 shows how to read one. Expect many short runs; a goal is a question, not a failure.</p>
</div>
</section>
{body}
<section class="band end" id="next">
<div class="wrap">
<h2>What changed from Rust, and where to go next</h2>
<table class="stack"><thead><tr><th>Idea</th><th>Rust</th><th>Rattle</th><th>Module</th></tr></thead><tbody>
<tr><td>Panics and termination</td><td>Any function may panic or loop</td><td><code>#[total]</code>: proved never to panic and always to return</td><td>2</td></tr>
<tr><td>Arithmetic and indexing</td><td>Checked at run time</td><td>Proved at build time, no run-time check</td><td>2, 4</td></tr>
<tr><td>Dropping values</td><td>Dropped when they go out of scope</td><td>Linear unless <code>Drop</code> or <code>Copy</code></td><td>2</td></tr>
<tr><td>What a function does</td><td>Docs and tests</td><td><code>ensures</code>, checked for all inputs</td><td>3</td></tr>
<tr><td>Preconditions</td><td><code>unsafe</code> and a promise</td><td><code>requires</code>, proved by each caller</td><td>4</td></tr>
<tr><td>Mutation</td><td><code>&amp;mut T</code></td><td><code>.old</code> and <code>.new</code> in contracts</td><td>5</td></tr>
<tr><td>Loops</td><td>Tests</td><td>Invariants and measures</td><td>6</td></tr>
<tr><td>Libraries</td><td>Trust their docs</td><td>Use their contracts; prove lemmas</td><td>7</td></tr>
<tr><td>Review</td><td>Read the code</td><td>Read the contracts and specs</td><td>8</td></tr>
<tr><td>Type validity</td><td>Private fields</td><td>Ghost invariants and models</td><td>9</td></tr>
</tbody></table>
<p>Next: <code>tests/programs/cat</code> for contracts about IO, <code>examples/exprc</code> for a whole verified compiler, <code>docs/BY_HAND.md</code> for raw pointers, and <code>skills/rattle/SKILL.md</code> with <code>docs/REFERENCE.md</code> for the rules.</p>
<p class="note">Rattle is an unmaintained research preview with known holes; see <code>docs/THREAT_MODEL.md</code> before relying on a verdict.</p>
</div>
</section>
<script>
{{
  for (const b of document.querySelectorAll('.cp')) {{
    b.addEventListener('click', async () => {{
      const t = b.closest('.code').querySelector('code').textContent;
      try {{ await navigator.clipboard.writeText(t); b.textContent = 'Copied'; }}
      catch (e) {{ b.textContent = 'Select and copy'; }}
      setTimeout(() => {{ b.textContent = 'Copy'; }}, 1500);
    }});
  }}
}}
</script>
</body>
</html>
'''
(ROOT / "course.html").write_text(page)
print("wrote", ROOT / "course.html", len(page), "bytes")
