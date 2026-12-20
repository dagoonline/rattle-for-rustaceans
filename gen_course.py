"""Builds index.html from the verified course crates.

Every code block is read from disk, so the page shows exactly what the compiler checked.
Usage: python3 -I gen_course.py <path to rattle/learn/course>
"""
import html
import re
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
        "id": "m1", "dir": "m01_dialect", "title": "Rust code in Rattle",
        "body": [
            ("p", "Rattle accepts ordinary Rust. A `.rs` file, or a module marked `#![dialect(Rust)]`, is compiled with Rust's rules: overflow and out-of-bounds indices panic, and every type can be dropped. The compiler translates it to plain Rattle, so it goes through the same borrow checker, proofs and backend as everything else."),
            ("p", "For such code the build proves memory safety and nothing more. The program below has no undefined behaviour, including inside the standard library code it calls, but it can still panic, loop or print a wrong answer."),
            ("files", ["m01_dialect/src/main.rs"]),
            ("cmd", "bazel run //learn/course/m01_dialect"),
            ("out", "5 words, 41 letters, longest: ownership\n[\"OWNERSHIP\", \"BORROWING\"]", "Output"),
        ],
        "exercise": {
            "goal": "Compare how Rust and plain Rattle handle the same out-of-bounds index, then fix the Rattle version.",
            "steps": [
                "In `m01_dialect/src/main.rs`, add `println!(\"{}\", words[10]);` at the end of `main`. There are only five words. Run `bazel run //learn/course/m01_dialect`. The build succeeds, and the program prints `panicked at … index out of bounds` and exits with `SIGILL` (code 132). Panics abort; there is no unwinding. Remove the line again.",
                "The starter below contains the same index in a `.rt` file, which is compiled as plain Rattle. Run its `.dev` command. The build fails with the goal `10 < (length args.words.now)`, which it cannot prove.",
                "Change `tenth` to return `0` when the slice has no element at index 10. Run the command again. When it prints nothing, the index is proved in bounds and the compiled code contains no bounds check.",
            ],
            "cmd": "bazel run //learn/course/m01_dialect/starter:m01_starter.dev",
            "done": "the `.dev` command prints nothing.",
            "starter": ["m01_dialect/starter/src/lib.rt"],
            "errors": "error: `tenth` has goals that its tactic doesn't prove\n --> learn/course/m01_dialect/starter/src/lib.rt:5:1\n    goal in_bounds-words, line 6 : 10 < (length args.words.now)",
            "hints": [
                "The goal is the condition the code has to establish before indexing: `10 < length words`.",
                "Use `if words.len() > 10 { .. } else { 0 }`. Inside the `if` branch the condition is known, and the goal follows from it.",
            ],
            "solution": ["m01_dialect/solution/src/lib.rt"],
        },
    },
    {
        "id": "m2", "dir": "m02_obligations", "title": "Operators are goals, and types are linear",
        "body": [
            ("p", "From this module on, the code is plain Rattle in `.rt` files. In Rust, `a + b` on integers panics in debug builds and wraps in release builds. In Rattle it has no run-time check. Instead, the build has to prove that it cannot overflow. The same applies to `- * / % << >>`, to indexing, to `as` casts and to float operators."),
            ("p", "Each such fact, for example that `a + b` does not overflow, is a goal. The default tactic proves most goals that hold. When it fails, the build prints the goal and usually a counterexample."),
            ("h", "Reading a counterexample"),
            ("p", "A counterexample line such as `at known.args.a = 255` gives values for which the goal is false. `args.a` is the parameter `a`, and `known.X = v` means `X` has the value `v`. Later modules print values in the same form."),
            ("h", "Linear types"),
            ("p", "Rust types are affine: a value can be used at most once, and if it is never used, the compiler drops it at the end of its scope. Rattle types are linear by default: each value must be used exactly once, and letting one go out of scope unused is a compile error."),
            ("p", "A value is used when it is moved: passed to a function, returned, stored in another value, or destructured by a pattern that names every field. Reading a field such as `r.value` copies the field but does not use `r`. A type with `#[derive(Drop)]` behaves as in Rust, and `Copy` types can also be duplicated. Generic code that lets a `T` go out of scope needs the bound `T: Drop`."),
            ("code", "pub struct Reading {\n    pub value: u8,\n}\n\n// Used up by a pattern that names every field: no `Drop` needed.\npub fn take_apart(r: Reading) -> u8 {\n    let Reading { value } = r;\n    value\n}\n\n// Used up by passing it on: returning moves it to the caller.\npub fn pass_on(r: Reading) -> Reading {\n    r\n}", "Two ways to use up a linear value (both build)"),
            ("p", "Linear types suit values that must be handled explicitly, such as a transaction that has to be committed or rolled back."),
            ("h", "#[total] and the proofs folder"),
            ("p", "Most functions in this course are marked `#[total]`. For these, the build also proves that the function never panics and always returns. Total functions cannot do IO. A plain Rattle function without the attribute may panic or loop, but still has no undefined behaviour."),
            ("p", "Each crate has a `proofs/Lib.antt` file. Up to module 5 it is always the file below and you do not need to edit it. Its last line enables the default tactic."),
            ("files", ["m02_obligations/proofs/Lib.antt"]),
        ],
        "exercise": {
            "goal": "Make the crate build without changing the function signatures.",
            "steps": [
                "The build first fails on `discard`, because `r` goes out of scope unused. Either make `Reading` droppable or use `r` explicitly, as in the example above.",
                "It then fails on `average`, because `a + b` can overflow. Rewrite the body so that it still returns the floor of `(a + b) / 2`. Contracts are introduced in module 3, so nothing checks the result yet; check by hand that `average(255, 255)` is 255 and `average(1, 2)` is 1.",
            ],
            "cmd": "bazel run //learn/course/m02_obligations/starter:m02_starter.dev",
            "done": "the `.dev` command prints nothing and `average` still returns the floor of the mean.",
            "starter": ["m02_obligations/starter/src/lib.rt"],
            "errors": "error: a value that can't be dropped is lost here; pass it on, or give its type `Drop` by a derive or a bound\n  --> learn/course/m02_obligations/starter/src/lib.rt:15:34\n   |\n15 | pub fn discard(r: Reading) -> u8 {\n   |                                  ^\n\nand, once that is fixed (trimmed):\n\nerror: `average` has goals that its tactic doesn't prove\n    goal overflow_add-result, line …: (args.a + args.b) < (2 ^ 8)\n      -- The hypotheses hold, and the goal fails, … at `known.args.a` = `255`",
            "hints": [
                "Adding `#[derive(Drop)]` to `Reading` is the shortest fix for `discard`.",
                "For `average`, halve each number before adding, and add back the remainders `(a % 2 + b % 2) / 2`. Alternatively, convert both to `u16`, add, halve and convert back. The final `as u8` is also a goal, and the tactic proves it.",
            ],
            "solution": ["m02_obligations/src/lib.rt"],
            "solution_note": "`average` and `widen_average` are the two approaches from the hint.",
        },
    },
    {
        "id": "m3", "dir": "m03_contracts", "title": "Contracts",
        "body": [
            ("p", "A contract states what a function requires and what it guarantees, and the build checks it for every possible input. Here is a function with a guarantee, an `ensures` clause. `result` is the return value, and `specs.larger` is defined in the crate's `specs/Lib.antt`."),
            ("snippet", "m03_contracts/src/lib.rt", "#[total]\npub fn max", "src/lib.rt"),
            ("files", ["m03_contracts/specs/Lib.antt"]),
            ("p", "Clauses and specs are written in AnTT and are never executed. Numbers in them are natural numbers (`ℕ`). `≡` is equality, `≤` and `<` compare, `×` means and, and `→` means implies. Functions are applied without parentheses or commas, so `specs.larger x y` corresponds to `specs::larger(x, y)`. In the spec, `abbrev pub` makes a definition visible to clauses and tactics, and `cond (ltb x y) y x` is `if x < y { y } else { x }`."),
            ("p", "A `requires` clause states what callers must prove. The exercise's `clamp` requires `lo ≤ hi`. `specs.clamp lo hi x` is a separate definition and takes its arguments in a different order from `clamp(x, lo, hi)`."),
            ("h", "Reading a goal"),
            ("p", "In `goal returns, line 15 : ⟦result ≡ specs.clamp lo hi x⟧ where x = args.x, …, result = if-x-lo.value`, the text between `⟦ ⟧` is the clause as written, and `where` lists what each name refers to. `if-x-lo.value` is the value of the `if x < lo` expression, which is the function's return value."),
        ],
        "exercise": {
            "goal": "Fix `clamp` using the counterexample, then add a second clause.",
            "steps": [
                "Run the command and read the values of `x`, `lo` and `hi` in the counterexample, along with the results of the spec and of the body. Fix the body.",
                "Add a second clause, `ensures in_range { .. }`, stating that `result` is between `lo` and `hi`, inclusive. `in_range` is a label of your choice. The build reports this goal as `returns-clause-in_range`.",
            ],
            "cmd": "bazel run //learn/course/m03_contracts/starter:m03_starter.dev",
            "done": "the `.dev` command prints nothing with both clauses in place.",
            "starter": ["m03_contracts/starter/src/lib.rt"],
            "errors": "error: `clamp` has goals that its tactic doesn't prove\n --> learn/course/m03_contracts/starter/src/lib.rt:5:1\n      requires : ⟦lo ≤ hi⟧ where lo = args.lo, hi = args.hi\n      …\n    goal returns, line 15 : ⟦result ≡ specs.clamp lo hi x⟧ where x = args.x, lo = args.lo, hi = args.hi, result = if-x-lo.value\n      -- The hypotheses hold, and the goal fails, … at `Rattle.m03_starter.specs.clamp known.args.lo known.args.hi known.args.x` = `0`, `known.if-x-lo.value` = `2`, `known.args.x` = `2`\n      -- … `known.args.lo` = `0`\n      -- `known.args.hi` = `0`, …",
            "hints": [
                "With `x = 2`, `lo = 0` and `hi = 0`, the spec gives 0 and the body returns 2. Check which branch the body takes for these values.",
                "Write the range as two comparisons in parentheses, joined by `×`.",
            ],
            "solution": ["m03_contracts/src/lib.rt"],
        },
    },
    {
        "id": "m4", "dir": "m04_requires", "title": "Preconditions and callers",
        "body": [
            ("p", "`xs[i]` in Rattle is a goal, where Rust checks the bound at run time or skips the check with `get_unchecked` inside `unsafe`. A function can state `requires { i < length xs.now }`, and then every caller has to prove that condition. Nothing is checked at run time."),
            ("p", "The starter uses several new constructs. `#![targets(\"x86_64-linux\")]` fixes `usize` at 64 bits, which removes goals that would otherwise have to hold on 32-bit targets. For a shared reference `xs`, the clause `xs.now` is the value it points to, here the slice viewed as a list. `length l` is the length of a list, and `item_at l i` is `Some` of the element at index `i`, or `None` past the end. The `ghost { .. }` line imports `item_at` for use in clauses."),
            ("p", "Callers see a function's contract, not its body. Once `get` has a precondition, each caller must establish it from what it knows at the call site, for example from an enclosing `if`."),
        ],
        "exercise": {
            "goal": "Add the precondition that `get` needs, then make `first_or` satisfy it.",
            "steps": [
                "Run the command. The build fails on the index in `get`. Add a `requires` clause so that the index goal follows from it.",
                "Run it again. The build now fails in `first_or`, which calls `get(xs, 0)` without knowing that `xs` is non-empty. Change `first_or`, not `get`. According to its contract, it returns `default` for an empty slice.",
            ],
            "cmd": "bazel run //learn/course/m04_requires/starter:m04_starter.dev",
            "done": "the `.dev` command prints nothing and `get` still has no run-time check.",
            "starter": ["m04_requires/starter/src/lib.rt"],
            "errors": "error: `get` has goals that its tactic doesn't prove\n --> learn/course/m04_requires/starter/src/lib.rt:9:1\n    goal in_bounds-xs, line 12 : args.i < (length args.xs.now)",
            "hints": [
                "The goal already states the required fact. Write it as a `requires` clause using the parameter names, without the `args.` prefix.",
                "In `first_or`, check `xs.len() > 0` before calling `get`.",
            ],
            "solution": ["m04_requires/src/lib.rt"],
        },
    },
    {
        "id": "m5", "dir": "m05_mut", "title": "Mutable references",
        "body": [
            ("p", "For a `&mut` parameter `x`, a clause can refer to `x.old`, the value on entry, and `x.new`, the value when the borrow ends. A contract on a `&mut` parameter therefore describes how the value changes."),
            ("p", "Because the borrow checker rules out aliasing, contracts can treat each mutable reference as a pair of values. Most safe code is proved this way. Code that uses raw pointers, and for now some safe code, needs manual proofs; see `docs/BY_HAND.md` in the Rattle repository."),
        ],
        "exercise": {
            "goal": "Fix `swap`, then make `bump` saturate at 255 and give it a contract.",
            "steps": [
                "`swap` has a correct contract and a wrong body. The goal shows which part of the contract fails. Fix the body.",
                "`bump` overflows at 255. Change it so that 255 stays 255, then add an `ensures` clause that gives `c.new` in terms of `c.old`.",
            ],
            "cmd": "bazel run //learn/course/m05_mut/starter:m05_starter.dev",
            "done": "the `.dev` command prints nothing and `bump` has an `ensures` clause.",
            "starter": ["m05_mut/starter/src/lib.rt"],
            "errors": "error: `swap` has goals that its tactic doesn't prove\n --> learn/course/m05_mut/starter/src/lib.rt:7:1\n    goal returns, line 11 : ⟦(a.new ≡ b.old) × (b.new ≡ a.old)⟧ where a = args.a, b = args.b\nerror: `bump` has goals that its tactic doesn't prove\n  --> learn/course/m05_mut/starter/src/lib.rt:15:1\n    goal overflow_add-c, line 16 : (args.c.old + 1) < (2 ^ 8)",
            "hints": [
                "After `*a = *b;` the original value of `a` is lost, so `*b = *a;` writes `b`'s value back to `b`. Store `*a` in a local variable first.",
                "Increment only if `*c < 255`. Clauses have a built-in `min`, applied as `min x y`, so `c.new` is `min (c.old + 1) 255`.",
            ],
            "solution": ["m05_mut/src/lib.rt"],
        },
    },
    {
        "id": "m6", "dir": "m06_loops", "title": "Loop invariants and measures",
        "body": [
            ("p", "Each loop needs an invariant, a fact that holds at the start of every iteration. In a `#[total]` function, a `while` or `loop` also needs a measure, a natural number that decreases on every iteration, which proves that the loop ends. A `for` loop over a slice does not need one. Invariants and measures go in `proofs/Invariants.antt`; the code does not change."),
            ("p", "This is the first module in which you edit proof files. The code and contracts are in `src/lib.rt`, and the spec is in `specs/Lib.antt`. The spec defines `occurrences` by cases on the list: `[]` is the empty list, and `x ∷ rest` is a list with first element `x`, like Rust's `[x, rest @ ..]`. `eqb x key` is `x == key`."),
            ("files", ["m06_loops/starter/src/lib.rt", "m06_loops/specs/Lib.antt"]),
            ("h", "The invariants file"),
            ("p", "The starter's `proofs/Invariants.antt` is shown below. Its parts are:"),
            ("list", [
                "The header and the import block, which are boilerplate and can be copied as they are.",
                "`abbrev pub count_equal {𝓁} : count_equal-given {𝓁, _}`, which declares the invariants for `count_equal`. The build generates the type `count_equal-given`. `{𝓁}` is also boilerplate.",
                "`record { loop-x = ..; }`, with one field per loop. A loop is named after its `for` variable, or after the first variable in its condition, giving `loop-x` and `loop-i`. A `while` loop's measure is a second field, such as `loop-i-measure`.",
                "`λ now. P`, a function from the loop state `now` at the start of an iteration to the fact `P`. `now.count` is the variable `count`, and `now.x-iterator` is the list of elements the `for` loop has not reached yet. A `&` parameter is written `now.xs.now` in an invariant but `now.xs` in a measure.",
                "`(j : ℕ) → P`, which means that `P` holds for every natural number `j`. `≢` means not equal.",
            ]),
            ("p", "After the loop, and inside its body, the build knows only what the invariant states. Any fact needed there, including bounds that rule out overflow, must be part of it."),
            ("files", ["m06_loops/starter/proofs/Invariants.antt"]),
        ],
        "exercise": {
            "goal": "Fix the proofs. The code and contracts are correct. The first build reports two errors; the third appears after both are fixed.",
            "steps": [
                "In `proofs/Invariants.antt`, the invariant of `count_equal` does not bound `count`, so `count += 1` may overflow. Add a second fact to `loop-x` with `×` that bounds `now.count`.",
                "In the same file, add the field `loop-i-measure` to `find`. It must decrease on every iteration and cannot go below zero.",
                "One goal remains, for the clause `ensures miss`, which the default tactic cannot prove without a written proof. The output prints the declaration to add. Add it, with a proof, to `proofs/Lib.antt`, shown below. Hint 3 gives the proof.",
            ],
            "cmd": "bazel run //learn/course/m06_loops/starter:m06_starter.dev",
            "done": "the `.dev` command prints nothing.",
            "starter": ["m06_loops/starter/proofs/Lib.antt"],
            "errors": "error: missing field(s) of `find-given`: loop-i-measure\n  --> learn/course/m06_loops/starter/proofs/Invariants.antt:27:8\nerror: `count_equal` has goals that its tactic doesn't prove\n  --> learn/course/m06_loops/starter/src/lib.rt:11:1\n    goal overflow_add-count, line 17 : (loop-x.count + 1) < (address_space target)\n\nand, once both are fixed:\n\nerror: `find` has goals that its tactic doesn't prove\n    goal returns-clause-miss, line 36 : ⟦result ≡ None → (i : ℕ) → item_at xs.now i ≢ Some key⟧ …\n    otherwise answer each goal in proofs/, like this:\n      pub find-returns-clause-miss {𝓁} : find-returns-clause-miss-goal {𝓁}",
            "hints": [
                "`address_space target` is the size of the address space, `usize::MAX + 1` on x86-64. Since `count` grows by at most one per element, `now.count + length now.x-iterator ≤ length now.xs.now` bounds it.",
                "The remaining distance works as a measure: `loop-i-measure = λ now. length now.xs - now.i;`. In a measure, `now.xs` has no `.now`.",
                "Goal types are in a generated module named after the crate, `Rattle.<crate>.crate.needs`, where `<crate>` is the Bazel target name, here `m06_starter`. Add `from Rattle.m06_starter.crate.needs use find-returns-clause-miss-goal` to the imports. Then add `pub find-returns-clause-miss {𝓁} : find-returns-clause-miss-goal {𝓁}` and the proof `find-returns-clause-miss known _ i found = grind (elements, known.loop-i.invariant i)`. The proof is a function. `known` holds the facts available at that point, and `i` is the index from the clause. `grind` searches for a proof from the facts it is given. The default tactic cannot choose the index at which to apply the invariant, so the proof passes `known.loop-i.invariant i`.",
            ],
            "solution": ["m06_loops/proofs/Invariants.antt", "m06_loops/proofs/Lib.antt"],
            "solution_note": "The solution crate is named `m06_loops`, so its import is `Rattle.m06_loops.crate.needs`. In the starter, use `m06_starter`.",
        },
    },
    {
        "id": "m7", "dir": "m07_lemmas", "title": "Lemmas by induction",
        "body": [
            ("p", "This crate depends on the module 6 solution crate, `//learn/course/m06_loops`, not on your starter, and calls `count_equal` twice. A caller sees only `count_equal`'s contract. The contract of `count_in_both` is stated in terms of `occurrences key (a ++ b)`, where `++` joins two lists. Connecting the two results to that statement requires a fact about `occurrences` and `++` that holds for all lists. Proving it needs induction, and tactics do not do induction."),
            ("p", "A lemma is a named, proved fact. Its type is the statement and its definition is the proof. An induction proof over lists has one clause for the empty list and one for `x ∷ xs`, in which a recursive call on `xs` provides the induction hypothesis. The following lemma is part of the solution crate:"),
            ("snippet", "m07_lemmas/proofs/Lib.antt", "-- A worked example", "proofs/Lib.antt"),
            ("p", "A rule set lists the facts the default tactic may use, as in `pub ruleset default_tactic = (auto, ..)`, where `auto` is the standard set. A lemma added to it is available for every goal."),
        ],
        "exercise": {
            "goal": "Prove the two lemmas that the remaining goals need, and add both to the rule set.",
            "steps": [
                "The goal `returns` needs a fact that relates `occurrences key (xs ++ ys)` to `occurrences key xs` and `occurrences key ys`. State it as a lemma in `proofs/Lib.antt`, prove it in the same way as `length-append`, and add it to the rule set.",
                "The goal `overflow_add-result` needs a bound on each count. State a lemma that `occurrences key xs` is at most `length xs`, prove it, and add it as well.",
            ],
            "cmd": "bazel run //learn/course/m07_lemmas/starter:m07_starter.dev",
            "done": "the `.dev` command prints nothing.",
            "starter": ["m07_lemmas/starter/src/lib.rt", "m07_lemmas/starter/proofs/Lib.antt"],
            "errors": "error: `count_in_both` has goals that its tactic doesn't prove\n  --> learn/course/m07_lemmas/starter/src/lib.rt:10:1\n    goal overflow_add-result, line 13 : (count_equal.result + count_equal-2.result) < (address_space target)\n    goal returns, line 13 : ⟦result ≡ specs.occurrences key (a.now ++ b.now)⟧ where a = args.a, b = args.b, key = args.key, result = count_equal.result + count_equal-2.result",
            "hints": [
                "The first statement is `(key : ℕ) (xs ys : List ℕ) → occurrences key (xs ++ ys) ≡ occurrences key xs + occurrences key ys`.",
                "The second uses `≤` instead of `≡`. With it, the tactic bounds each count by the slice's length, which it already knows is far below `usize::MAX`.",
                "Both proofs have the same two clauses as `length-append`, with `key` as an additional first argument: `lemma _ [] .. = grind` and `lemma key (x ∷ xs) .. = grind (lemma key xs ..)`. Here `..` stands for the remaining arguments, if there are any.",
            ],
            "solution": ["m07_lemmas/proofs/Lib.antt"],
        },
    },
    {
        "id": "m8", "dir": "m08_pitfalls", "title": "Contracts that prove too little",
        "body": [
            ("p", "A contract can be proved and still say much less than intended, and the build gives no warning. The build checks every proof, so a reviewer can skip `proofs/` and read the contracts and specs to see what is guaranteed."),
            ("p", "The starter for this module builds, but no function in it does what its doc comment says. The causes are documented in `docs/THREAT_MODEL_DETAILS.md` in the Rattle repository. Two pieces of syntax are new: `elim x [ pattern ↦ P | pattern ↦ Q ]` is a `match` inside a clause, and the crate's constants are available in clauses as `types.NAME`, for example `types.LIMIT`."),
            ("list", [
                "A constant in a clause pattern binds a variable. In Rust, the pattern `Some(LIMIT)` compares with the constant. In a clause, `Some LIMIT` introduces a new variable called `LIMIT` and matches any `Some`.",
                "Subtraction stops at 0. Clause numbers are natural numbers, so `a - b` is 0 whenever `b > a`.",
                "A clause can hold for every result. `result ≤ 255` is true of every `u8`.",
            ]),
            ("p", "One way to find such contracts is to break the function body on purpose once the contract is proved, and check that the build then fails. A related case, in Rattle's own parser specification, is described in the post [Three bugs in Anthropic's verified Rattle parser](https://modulovalue.com/blog/bugs-in-a-verified-parser/)."),
        ],
        "exercise": {
            "goal": "Change each contract to state what its doc comment says, then fix the body.",
            "steps": [
                "Choose a function, read its doc comment, and work out which of the three problems its contract has.",
                "Rewrite the contract and run the command. The build must now fail on the existing body and print a counterexample. If it still passes, the contract is still too weak.",
                "Fix the body and run the command until it prints nothing.",
            ],
            "cmd": "bazel run //learn/course/m08_pitfalls/starter:m08_starter.dev",
            "done": "each contract matches its doc comment, the build failed on each original body, and it passes with the fixed bodies.",
            "starter": ["m08_pitfalls/starter/src/lib.rt"],
            "errors": "INFO: Build completed successfully\n\nand, with contracts that say what the doc comments say (trimmed):\n\nerror: `cap` has goals that its tactic doesn't prove\n      -- … at `known.args.x` = `11`, `known.if-x-ge10.value` = `std.Option.some 11`\nerror: `distance` has goals that its tactic doesn't prove\nerror: `half_up` has goals that its tactic doesn't prove",
            "errors_label": "What the build prints for the starter, and after the contracts are fixed",
            "hints": [
                "For `cap`, bind a variable and compare it: `Some v ↦ (v ≡ types.LIMIT) × ..`.",
                "For `distance`, `max a b - min a b` does not go below zero.",
                "For `half_up`, state the value: `result ≡ (x + 1) / 2`.",
            ],
            "solution": ["m08_pitfalls/src/lib.rt"],
        },
    },
    {
        "id": "m9", "dir": "m09_types", "title": "Type invariants and models",
        "body": [
            ("p", "In Rust, a type's validity condition is kept by making fields private and checking it in each method that changes them. In Rattle, a `ghost` field states the condition. Every method that changes a value has to prove that the condition still holds, and every method may assume it."),
            ("p", "The field `ghost even: { n % 2 ≡ 0 }` exists only in proofs. `impl Model for Even` defines how contracts see the type. `ghost Value = { ℕ };` makes an `Even` a natural number in contracts, and `ghost Even = { λ n. n };` computes that number from the struct's fields. `λ n. n` is the closure `|n| n`. This is why `new` can state `result ≡ 0`, and why `self.old` and `self.new` are numbers."),
            ("p", "In error messages, `fields_of-self.n` refers to the struct's field `n`, as opposed to its model."),
        ],
        "exercise": {
            "goal": "Replace `bump`, which breaks the invariant, with `add_two`, and extend the contract of `get`.",
            "steps": [
                "Run the command and read why `bump` cannot be proved. No contract can fix it, because adding 1 to an even number gives an odd number, so the method has to change.",
                "Replace `bump` with `pub fn add_two(&mut self)`. Give it `bump`'s two clauses with 2 in place of 1. Module 10 calls `add_two` and relies on this contract.",
                "Add the clause `ensures even { result % 2 ≡ 0 }` to `get`; `even` is only a label. Then work out why the build proves it with no further changes.",
            ],
            "cmd": "bazel run //learn/course/m09_types/starter:m09_starter.dev",
            "done": "the `.dev` command prints nothing, `add_two` has replaced `bump`, and `get` has the new clause.",
            "starter": ["m09_types/starter/src/lib.rt"],
            "errors": "error: `impl-Even-bump` has goals that its tactic doesn't prove\n  --> learn/course/m09_types/starter/src/lib.rt:34:5\n    goal invariant_of-self, line 38 : Even-invariant-Even-as-written (fields_of-self.n + 1)\n      -- at `Prim.Native.Nat.◌%◌ (Prim.Native.Nat.◌+◌ known.fields_of-self.n 1) 2` = `1`, `known.fields_of-self.n` = `0`",
            "hints": [
                "`add_two` needs `requires { self.old + 2 < 256 }`, so that `self.n += 2` cannot overflow, and `ensures { self.new ≡ self.old + 2 }`.",
                "A method that takes `&self` may assume the invariant of `self`, and the new clause follows from it.",
            ],
            "solution": ["m09_types/src/lib.rt"],
        },
    },
    {
        "id": "m10", "dir": "m10_capstone", "title": "A program from verified parts",
        "body": [
            ("p", "This binary has a `main` in the Rust dialect that does the IO and calls the solution crates of modules 6, 7 and 9."),
            ("files", ["m10_capstone/BUILD.bazel", "m10_capstone/src/main.rs"]),
            ("p", "`add_two` has a `requires` clause, so `main` has to prove it, even though `main` is in a `.rs` file. Without a `proofs/` folder the build fails:"),
            ("out", "error: `main` has goals that proofs/ doesn't answer\n --> learn/course/m10_capstone/src/main.rs:8:1\n    goal add_two-requires, line 21 : ⟦self.old + 2 < 256⟧ where self = { old = new-e.result; new = borrow-add_two.new; }\n    goal add_two-2-requires, line 22 : ⟦self.old + 2 < 256⟧ where self = { old = borrow-add_two.new; new = borrow-add_two-2.new; }"),
            ("p", "A `proofs/Lib.antt` that enables the default tactic is enough, because `Even::new` ensures 0 and each `add_two` ensures an increase of 2:"),
            ("files", ["m10_capstone/proofs/Lib.antt"]),
            ("cmd", "bazel run //learn/course/m10_capstone"),
            ("out", "3 appears 3 times in the morning\n3 appears 4 times all day\nfirst 9 is at index 3\neven number: 4", "Output"),
        ],
        "exercise": {
            "goal": "Three independent extensions. Each is complete when `bazel run //learn/course/m10_capstone` builds and runs.",
            "steps": [
                "Call `e.add_two()` 200 times in a `for` loop. The build fails. Explain why no proof could make it pass.",
                "Add `count_greater(xs: &[u32], limit: u32) -> usize` to the module 6 crate in `learn/course/m06_loops/`: the code in `src/lib.rt`, a spec in `specs/Lib.antt` based on `occurrences`, and an invariant in `proofs/Invariants.antt` based on the one for `count_equal`. Call it from `main`.",
                "Port a small Rust program of your own to `src/main.rs`, then move one of its functions into a new verified crate. To create the crate, copy an existing crate folder such as `m03_contracts/`, rename the target in its `BUILD.bazel`, add `visibility = [\"//visibility:public\"]` to it, and add its label to this binary's `deps`.",
            ],
        },
    },
]


def inline(text):
    """Escape, then turn `x` into <code>x</code>."""
    def bold(s):
        s = re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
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
        elif kind == "h":
            blocks.append(f"<h3 class=\"sub\">{inline(rest[0])}</h3>")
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
            exb.append(f'<p class="done">The exercise is complete when {inline(ex["done"])}</p>')
    if "starter" in ex:
        exb.append(files(ex["starter"]))
    if "errors" in ex:
        exb.append(out(ex["errors"], ex.get("errors_label", "What the build prints")))
    if "hints" in ex:
        exb.append("<details><summary>Hints</summary><ul>" + "".join(f"<li>{inline(h)}</li>" for h in ex["hints"]) + "</ul></details>")
    if "solution" in ex:
        note = f'<p class="note">{inline(ex["solution_note"])}</p>' if "solution_note" in ex else ""
        exb.append(f'<details><summary>Solution, as verified in <code>learn/course/{m["dir"]}/</code></summary>{note}{files(ex["solution"])}</details>')
    stage, what = _where[m["id"]]
    return f'''<section class="band mod" id="{m["id"]}">
<div class="wrap mgrid">
<div class="rail"><div class="big" aria-hidden="true">{n}</div><div class="stg">{html.escape(stage)}</div></div>
<div class="main">
<h2><span class="vh">Module {n}: </span>{inline(m["title"])}</h2>
<p class="you">You write {inline(what)}</p>
{"".join(blocks)}
<div class="ex">{"".join(exb)}</div>
</div>
</div>
</section>'''


# The syllabus in the page header: the modules in four stages, with what each one has you write.
STAGES = [
    ("Checked by the build", [("m1", "nothing new: plain Rust"), ("m2", "arithmetic that can't overflow, `#[derive(Drop)]`")]),
    ("Stating behaviour", [("m3", "`ensures` and a spec"), ("m4", "`requires`"), ("m5", "`.old` and `.new`")]),
    ("Writing proofs", [("m6", "what each loop keeps true, and why it ends"), ("m7", "proofs by cases over lists")]),
    ("Specs and programs", [("m8", "contracts strong enough to catch bugs"), ("m9", "a `ghost` invariant and a model"), ("m10", "a Rust `main` on verified crates")]),
]
_num = {m["id"]: (i + 1, m) for i, m in enumerate(MODULES)}
_where = {mid: (name, what) for name, rows in STAGES for mid, what in rows}
assert sorted(x for _, rows in STAGES for x, _ in rows) == sorted(_num), "every module in exactly one stage"
steps = "".join(
    f'<div class="stage"><h2 class="sh">{html.escape(name)}</h2><ol class="mods">'
    + "".join(
        f'<li><a href="#{mid}"><span class="mn">{_num[mid][0]}</span><span class="mt">{inline(_num[mid][1]["title"])}</span>'
        f'<span class="mw">You write {inline(what)}</span></a></li>'
        for mid, what in rows
    )
    + "</ol></div>"
    for name, rows in STAGES
)
links = "".join(f'<a href="#{m["id"]}" title="{html.escape(m["title"])}">{i + 1}</a>' for i, m in enumerate(MODULES))
body = "\n".join(module_html(i + 1, m) for i, m in enumerate(MODULES))

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rattle for Rust developers</title>
<meta name="claude:search" content="A step-by-step course that teaches Rattle, a verified Rust-like language, to Rust developers. Ten modules go from plain Rust to contracts, loop invariants, lemmas and type invariants, each with a worked example, a failing starter exercise, the real compiler output, hints and a verified solution. Dark plum page that opens with a code window and the build error it causes, then a syllabus of the ten modules in four stages; each module has a large rose number beside its text.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;500&family=Inter:wght@400;600&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:dark;--bg:#1a0f1f;--ink:#fff;--soft:#d9cfe3;--dusk:#8f7aa8;--rose:#ff8fa3;--panel:#241628;--line:#3a2840}}
:root[data-theme=light],:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
html{{scroll-padding-top:64px;scroll-behavior:smooth}}
@media (prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.65 Inter,system-ui,sans-serif;overflow-x:clip}}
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
.hero{{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:clamp(24px,4vw,56px);align-items:center;padding-block:clamp(8px,3vw,40px)}}
@media(max-width:900px){{.hero{{grid-template-columns:minmax(0,1fr);min-height:0}}}}
h1{{font-size:clamp(40px,6vw,72px);letter-spacing:-.01em}}
.pic{{margin:0;display:grid;gap:14px}}
.win,.term{{border-radius:12px;overflow:hidden;border:1px solid var(--line);box-shadow:0 24px 48px -20px #000}}
.win{{background:#140b18;margin-right:clamp(0px,6%,48px)}}
.term{{background:#1d0d16;margin-left:clamp(0px,6%,48px);margin-top:-4px}}
.wh{{font:13px "JetBrains Mono",ui-monospace,monospace;color:var(--dusk);padding:9px 14px;background:#2a1a30;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.term .wh{{background:#3a1d2a;color:#ffb3c1}}
.pic pre{{background:transparent;padding:16px 18px}}
.pic .win code{{font-size:clamp(14px,1.6vw,17px)}}
.pic .term code{{color:#ffd5dd;font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere}}.pic .term pre{{padding-left:2.4em;text-indent:-1.4em}}
.pic mark{{background:#5a2238;color:#fff;border-radius:4px;padding:1px 3px;box-shadow:0 0 0 1px var(--rose)}}
.pic .e{{color:var(--rose);font-weight:600}}.pic b{{color:#fff;font-weight:400}}
figcaption{{font-size:14px;color:var(--dusk)}}figcaption code{{color:#fff}}
.sylband{{background:#140b18;border-block:1px solid var(--line)}}
.mgrid{{display:grid;grid-template-columns:150px minmax(0,780px);gap:clamp(16px,3vw,40px);max-width:1040px}}
.rail{{position:relative}}
.big{{font:300 clamp(64px,8vw,112px)/.9 "Inter Tight",sans-serif;color:var(--rose)}}
.stg{{font-size:14px;color:var(--dusk);margin-top:10px;font-weight:600}}
.main>p,.main li{{max-width:none}}
.you{{font-size:17px;color:#fff;margin:-6px 0 24px;padding-left:12px;border-left:2px solid var(--dusk)}}
.vh{{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}
@media(max-width:760px){{.mgrid{{grid-template-columns:minmax(0,1fr)}}.rail{{display:flex;align-items:baseline;gap:14px}}.big{{font-size:56px}}.stg{{margin:0}}}}
nav a[aria-current]{{background:var(--panel);color:var(--rose);box-shadow:inset 0 -2px 0 var(--rose)}}
.lede{{font-size:18px;color:var(--soft)}}
.syl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px}}
.stage{{background:var(--panel);border-radius:14px;padding:14px 12px 10px;border-top:3px solid var(--dusk)}}
.stage:last-child{{border-top-color:var(--rose)}}
h2.sh{{font:600 14px/1.3 Inter,sans-serif;color:var(--dusk);margin:0 0 6px 8px}}
.mods{{list-style:none;margin:0;padding:0}}
.mods a{{display:grid;grid-template-columns:2.2em minmax(0,1fr);column-gap:10px;align-items:baseline;padding:7px 8px;border-radius:8px;text-decoration:none;color:#fff;min-height:44px}}
.mods a:hover,.mods a:focus-visible{{background:#33203a;outline:2px solid var(--rose);outline-offset:-2px}}
.mn{{grid-row:span 2;font:500 22px/1 "Inter Tight",sans-serif;color:var(--rose)}}
.mt{{font-weight:600;line-height:1.3}}
.mw{{font-size:14px;color:var(--soft);line-height:1.35}}
.mw code{{font-size:.85em;white-space:nowrap}}
nav.toc{{position:sticky;top:0;z-index:5;background:rgba(26,15,31,.94);backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}}
nav .scroll{{display:flex;gap:4px;align-items:center;padding-block:8px}}@media(min-width:1150px){{nav .scroll.band{{padding-inline:calc((100% - 1040px)/2)}}}}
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
h3.sub{{color:#fff;font-size:19px;margin:28px 0 4px}}
details{{margin:12px 0;border:1px solid var(--line);border-radius:10px;padding:0 14px;background:#1f1224}}
summary{{cursor:pointer;min-height:44px;display:flex;align-items:center;font-weight:600;color:#fff}}
summary:focus-visible{{outline:2px solid var(--rose);border-radius:6px}}
details[open]{{padding-bottom:12px}}
.end{{background:var(--panel)}}
table{{border-collapse:collapse;width:100%;font-size:15px}}
th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top;color:var(--soft)}}
th{{color:var(--dusk);font-weight:600}}
td:first-child{{color:#fff}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--dusk)}}}}
</style>
<script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script>
</head>
<body>
<header class="band">
<div class="wrap hero">
<div>
<h1>Rattle for Rust developers</h1>
<p class="lede">A course in ten modules for programmers who know Rust. Each module introduces one part of Rattle and ends with an exercise: a small crate that does not build until you fix it.</p>
<p>The compiler output shown on this page comes from real builds, and every solution was verified with a Rattle compiler bootstrapped from source. The exercises are in <a href="https://github.com/dagoonline/rattle-for-rustaceans">github.com/dagoonline/rattle-for-rustaceans</a>. This course is not affiliated with Anthropic.</p>
</div>
<figure class="pic">
<div class="win"><div class="wh">src/lib.rt</div><pre><code>#[total]
pub fn average(a: u8, b: u8) -&gt; u8 {{
    <mark>(a + b)</mark> / 2
}}</code></pre></div>
<div class="term"><div class="wh">$ bazel run //learn/course/m02_obligations/starter:m02_starter.dev</div><pre><code><span class="e">error:</span> `average` has goals that its tactic doesn't prove
    goal overflow_add-result, line …: <b>(args.a + args.b) &lt; (2 ^ 8)</b>
      -- The hypotheses hold, and the goal fails, …
         at `known.args.a` = <b>`255`</b></code></pre></div>
<figcaption>Module 2. The build will not accept <code>(a + b) / 2</code> on <code>u8</code>, and says why: with <code>a = 255</code> the sum overflows.</figcaption>
</figure>
</div>
</header>
<section class="band sylband" aria-label="Syllabus">
<div class="wrap"><div class="syl">{steps}</div></div>
</section>
<nav class="toc" aria-label="Modules"><div class="scroll band" style="padding-block:0"><span class="lbl">Modules</span><a href="#setup">Setup</a>{links}<a href="#next">Summary</a></div></nav>
<section class="band setup" id="setup">
<div class="wrap mgrid">
<div class="rail"><div class="stg">Before module 1</div></div>
<div class="main">
<h2>Setup</h2>

<p>You need x86-64 Linux with AVX2, and a checkout of <a href="https://github.com/anthropics/rattle">anthropics/rattle</a>. The course was verified at commit <code>3237c14</code>. Build the compiler with <code>./bootstrap.sh</code> in its <code>rattle/</code> folder. This takes about three hours on 12 cores. The script needs GNU coreutils; if <code>ls --version</code> reports uutils, put GNU's tools first on <code>PATH</code>. Install Bazelisk as <code>bazel</code>. The first build of a course crate also checks Rattle's program logic and standard library. This takes about four minutes and 9&nbsp;GB of disk, and the result is cached.</p>
<p>Then clone the exercises into the checkout. The folder name matters, because the build labels are <code>//learn/course/...</code>:</p>
{code("cd rattle   # the rattle/ folder inside your checkout, next to build/" + chr(10) + "git clone https://github.com/dagoonline/rattle-for-rustaceans.git learn/course" + chr(10) + "bazel build //learn/course/...   # verifies every solution", "Get the exercises")}
<p>Contract clauses, specs and proofs are written in AnTT, the proof assistant that comes with Rattle. A crate keeps code, specs and proofs in separate folders. What a crate guarantees is stated by the contracts in <code>src/</code> and the definitions in <code>specs/</code>. The build checks <code>proofs/</code>, so readers of a crate do not need to read it. You will write proofs from module 6 on.</p>
<table class="stack"><thead><tr><th>Path</th><th>Holds</th></tr></thead><tbody>
<tr><td><code>src/</code></td><td>Code and contracts, <code>.rt</code> (or <code>.rs</code> for the Rust dialect)</td></tr>
<tr><td><code>specs/</code></td><td>AnTT definitions that contracts use</td></tr>
<tr><td><code>proofs/</code></td><td>AnTT proofs, invariants and lemmas</td></tr>
<tr><td><code>BUILD.bazel</code></td><td>A <code>rattle_library</code> or <code>rattle_binary</code></td></tr>
</tbody></table>
{cmd("bazel build //learn/course/...                                  # every solution, fully verified" + chr(10) + "bazel run //learn/course/m03_contracts/starter:m03_starter.dev    # one exercise, fast recheck" + chr(10) + "bazel build //learn/course/m03_contracts/starter:m03_starter      # the same, fully verified")}
<p>Each exercise is a starter crate that fails to build. Its <code>.dev</code> command rechecks only what changed and takes about a second. Run it, read the first error, edit the files under <code>starter/</code>, and repeat until it prints nothing. For a full verification, run <code>bazel build</code> on the same label without <code>.dev</code>, as in the last command above.</p>
<p>The build accepts code only after it has proved a set of facts about it, called goals. A tactic is an automatic prover that tries to prove each goal. When it fails, the build prints the goal, the facts it had, and usually a counterexample. Module 2 explains how to read this output.</p>
</div>
</div>
</section>
{body}
<section class="band end" id="next">
<div class="wrap mgrid">
<div class="rail"><div class="stg">After module 10</div></div>
<div class="main">
<h2>Summary</h2>
<table class="stack"><thead><tr><th>Idea</th><th>Rust</th><th>Rattle</th><th>Module</th></tr></thead><tbody>
<tr><td>Panics and termination</td><td>Any function may panic or loop</td><td><code>#[total]</code>: proved never to panic and always to return</td><td>2</td></tr>
<tr><td>Arithmetic and indexing</td><td>Checked at run time</td><td>Proved at build time, no run-time check</td><td>2, 4</td></tr>
<tr><td>Dropping values</td><td>Dropped when they go out of scope</td><td>Linear unless <code>Drop</code> or <code>Copy</code></td><td>2</td></tr>
<tr><td>What a function does</td><td>Documentation and tests</td><td><code>ensures</code>, checked for all inputs</td><td>3</td></tr>
<tr><td>Preconditions</td><td><code>assert!</code> at run time, or a documented <code>unsafe fn</code></td><td><code>requires</code>, proved by each caller</td><td>4</td></tr>
<tr><td>Mutation</td><td><code>&amp;mut T</code></td><td><code>.old</code> and <code>.new</code> in contracts</td><td>5</td></tr>
<tr><td>Loops</td><td>Tests</td><td>Invariants and measures</td><td>6</td></tr>
<tr><td>Libraries</td><td>Documentation</td><td>Use their contracts; prove lemmas</td><td>7</td></tr>
<tr><td>Review</td><td>The code and its tests</td><td>Read the contracts and specs</td><td>8</td></tr>
<tr><td>Type validity</td><td>Private fields</td><td>Ghost invariants and models</td><td>9</td></tr>
</tbody></table>
<p>For further reading in the Rattle repository: <code>tests/programs/cat</code> has contracts about IO, <code>examples/exprc</code> is a complete verified compiler, <code>docs/BY_HAND.md</code> covers raw pointers, and <code>docs/REFERENCE.md</code> has the full rules.</p>
<p class="note">Rattle is an unmaintained research preview and has known soundness holes. <code>docs/THREAT_MODEL.md</code> lists them.</p>
</div>
</div>
</section>
<script>{{
const navl=[...document.querySelectorAll('nav.toc a[href^="#"]')];
const byId=new Map(navl.map(a=>[a.getAttribute('href').slice(1),a]));
const spy=new IntersectionObserver(es=>{{for(const e of es)if(e.isIntersecting){{navl.forEach(a=>a.removeAttribute('aria-current'));const a=byId.get(e.target.id);if(a){{a.setAttribute('aria-current','location');a.scrollIntoView({{block:'nearest',inline:'nearest'}})}}}}}},{{rootMargin:'-30% 0px -60% 0px'}});
for(const id of byId.keys()){{const el=document.getElementById(id);if(el)spy.observe(el)}}
}}</script>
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
(ROOT / "index.html").write_text(page)
print("wrote", ROOT / "index.html", len(page), "bytes")
