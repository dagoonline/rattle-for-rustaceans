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
        'id': 'm1',
        'dir': 'm01_dialect',
        'title': 'Rust code in Rattle',
        'body': [
            ('p', "A `.rs` file, or a module with `#![dialect(Rust)]`, is compiled as Rust with some differences. Integer overflow, division by zero, out-of-range shifts and bad indices always panic, also where Rust would wrap on overflow in a release build. A panic aborts the process with `SIGILL` and does not unwind. Every type that the module declares can be dropped, so the dialect has no linear types of its own."),
            ('p', "The build proves that this code has no undefined behaviour. Most of the standard library it calls is proved too; `docs/THREAT_MODEL.md` lists the exceptions. The program can still panic, loop or print a wrong answer."),
            ('files', [
                'm01_dialect/src/main.rs',
            ]),
            ('cmd', 'bazel run //learn/course/m01_dialect'),
            ('out', '5 words, 41 letters, longest: ownership\n["OWNERSHIP", "BORROWING"]', 'Output'),
        ],
        'exercise': {
            'goal': 'Compare the same out-of-bounds index in Rust and in plain Rattle.',
            'steps': [
                'Add `println!("{}", words[10]);` at the end of `main` in `m01_dialect/src/main.rs` There are only five words. Run `bazel run //learn/course/m01_dialect`. The build succeeds. The program prints the two lines shown above, then panics with `index out of bounds` and exits with code 132 (`SIGILL`). Remove the line.',
                "Run the starter's `.dev` command. In a `.rt` file the same index is a build error.",
                'Make `tenth` return `0` when `words` has no element at index 10.',
            ],
            'cmd': 'bazel run //learn/course/m01_dialect/starter:m01_starter.dev',
            'done': 'the `.dev` command reports no errors.',
            'starter': [
                'm01_dialect/starter/src/lib.rt',
            ],
            'errors': "error: `tenth` has goals that its tactic doesn't prove\n --> learn/course/m01_dialect/starter/src/lib.rt:5:1\n    goal in_bounds-words, line 6 : 10 < (length args.words.now)",
            'hints': [
                'Check `words.len() > 10` before indexing.',
            ],
            'solution': [
                'm01_dialect/solution/src/lib.rt',
            ],
        },
    },
    {
        'id': 'm2',
        'dir': 'm02_obligations',
        'title': 'Operators are goals, and types are linear',
        'body': [
            ('p', 'From here on the code is plain Rattle, in `.rt` files. Arithmetic, indexing and `as` casts have no run-time checks. Each of them creates a goal, a fact the build must prove, such as that `a + b` does not overflow. The default tactic tries every goal. When it cannot prove one, the build prints the goal and the facts it had, and, if the goal is false, values that make it fail.'),
            ('p', 'In a counterexample, `known.args.a = 255` means the goal fails when the parameter `a` is 255.'),
            ('h', 'Linear types'),
            ('p', "A Rust value is used at most once and dropped if unused. A Rattle value must be used exactly once: moved into a function, returned, stored, or destructured by a pattern that names every field. Leaving it unused is an error. Reading a field such as `r.value` copies the field and does not use `r`. `#[derive(Drop)]` gives a type Rust's behaviour, and `Copy` types can also be duplicated."),
            ('code', 'pub struct Reading {\n    pub value: u8,\n}\n\n// Used up by a pattern that names every field: no `Drop` needed.\npub fn take_apart(r: Reading) -> u8 {\n    let Reading { value } = r;\n    value\n}\n\n// Used up by passing it on: returning moves it to the caller.\npub fn pass_on(r: Reading) -> Reading {\n    r\n}', 'Two ways to use up a linear value (both build)'),
            ('h', '#[total] and proofs/Lib.antt'),
            ('p', 'With `#[total]`, the build also proves that the function never panics and that it returns, assuming no thread is starved. A system call may block, so total code does no IO. A plain Rattle function without `#[total]` may panic or loop, but it still has no undefined behaviour. Each crate has a `proofs/Lib.antt`. Until module 6 it is the file below, which enables the default tactic.'),
            ('files', [
                'm02_obligations/proofs/Lib.antt',
            ]),
        ],
        'exercise': {
            'goal': 'Make the crate build without changing the signatures.',
            'steps': [
                '`discard` fails because `r` goes out of scope unused. Fix it.',
                '`average` fails because `a + b` can overflow. Rewrite it so that it still returns the floor of `(a + b) / 2`, for example 255 for `(255, 255)` and 1 for `(1, 2)`. Nothing checks the result until module 3.',
            ],
            'cmd': 'bazel run //learn/course/m02_obligations/starter:m02_starter.dev',
            'done': 'the `.dev` command reports no errors.',
            'starter': [
                'm02_obligations/starter/src/lib.rt',
            ],
            'errors': "error: a value that can't be dropped is lost here; pass it on, or give its type `Drop` by a derive or a bound\n  --> learn/course/m02_obligations/starter/src/lib.rt:15:34\n   |\n15 | pub fn discard(r: Reading) -> u8 {\n   |                                  ^\n\nand, once that is fixed (trimmed):\n\nerror: `average` has goals that its tactic doesn't prove\n    goal overflow_add-result, line …: (args.a + args.b) < (2 ^ 8)\n      -- The hypotheses hold, and the goal fails, … at `known.args.a` = `255`",
            'hints': [
                '`#[derive(Drop)]` on `Reading`.',
                '`a / 2 + b / 2 + (a % 2 + b % 2) / 2`, or compute in `u16` and cast back.',
            ],
            'solution': [
                'm02_obligations/src/lib.rt',
            ],
            'solution_note': '`widen_average` is the `u16` version.',
        },
    },
    {
        'id': 'm3',
        'dir': 'm03_contracts',
        'title': 'Contracts',
        'body': [
            ('p', '`ensures` states what holds when the function returns, for every input that meets its `requires`. `result` is the return value. `specs.larger` is defined in `specs/Lib.antt`.'),
            ('snippet', 'm03_contracts/src/lib.rt', '#[total]\npub fn max', 'src/lib.rt'),
            ('files', [
                'm03_contracts/specs/Lib.antt',
            ]),
            ('p', 'The text inside `requires { }` and `ensures { }`, and the definitions in `specs/`, are written in AnTT. The prover uses them at build time; they are not compiled into the program. In them, a `u8` or `usize` value is a mathematical natural number (`ℕ`): `a + b` never overflows, and `a - b` is 0 when `b > a`, with no error. Signed integers are `ℤ`, with their own operators such as `<ℤ`. `≡` is equality, `×` is and, `→` is implies. Functions are applied without parentheses: `specs.larger x y`. In the spec, `abbrev pub` makes a definition visible to clauses and tactics, and `cond (ltb x y) y x` means `if x < y { y } else { x }`.'),
            ('p', '`requires` states what the caller must prove. `specs.clamp lo hi x` takes its arguments in a different order from `clamp(x, lo, hi)`.'),
            ('p', 'In a goal, the text inside `⟦ ⟧` is your clause, and `where` says what each name stands for. `if-x-lo.value` is the value of the `if x < lo` expression.'),
        ],
        'exercise': {
            'goal': 'Fix `clamp`, then add a second clause.',
            'steps': [
                'Find the bug in the body from the counterexample.',
                'Add `ensures in_range { .. }`, stating that `result` is between `lo` and `hi`. The build reports the goal for this clause as `returns-clause-in_range`.',
            ],
            'cmd': 'bazel run //learn/course/m03_contracts/starter:m03_starter.dev',
            'done': 'the `.dev` command reports no errors with both clauses in place.',
            'starter': [
                'm03_contracts/starter/src/lib.rt',
            ],
            'errors': "error: `clamp` has goals that its tactic doesn't prove\n --> learn/course/m03_contracts/starter/src/lib.rt:5:1\n      requires : ⟦lo ≤ hi⟧ where lo = args.lo, hi = args.hi\n      …\n    goal returns, line 15 : ⟦result ≡ specs.clamp lo hi x⟧ where x = args.x, lo = args.lo, hi = args.hi, result = if-x-lo.value\n      -- The hypotheses hold, and the goal fails, … at `Rattle.m03_starter.specs.clamp known.args.lo known.args.hi known.args.x` = `0`, `known.if-x-lo.value` = `2`, `known.args.x` = `2`\n      -- … `known.args.lo` = `0`\n      -- `known.args.hi` = `0`, …",
            'hints': [
                'For `x = 2`, `lo = 0`, `hi = 0`, the body returns 2 instead of 0.',
                'Join two comparisons with `×`.',
            ],
            'solution': [
                'm03_contracts/src/lib.rt',
            ],
        },
    },
    {
        'id': 'm4',
        'dir': 'm04_requires',
        'title': 'Preconditions and callers',
        'body': [
            ('p', '`xs[i]` is a goal. `requires { i < length xs.now }` moves it to the callers, which must prove it at each call. Nothing is checked at run time. A caller sees the contract of `get`, not its body.'),
            ('p', 'In the starter, `#![targets("x86_64-linux")]` fixes `usize` at 64 bits. `xs.now` is the slice behind the reference, as a list. `length l` is the length of a list. `item_at l i` is `Some` of the element at index `i`, or `None` past the end. The `ghost { .. }` line imports it for clauses, as `get_elem?` renamed to `item_at`.'),
        ],
        'exercise': {
            'goal': 'Give `get` a precondition and make `first_or` meet it.',
            'steps': [
                'Add a `requires` clause to `get` from which the index goal follows.',
                'Change `first_or` so that it calls `get` only on a non-empty slice.',
            ],
            'cmd': 'bazel run //learn/course/m04_requires/starter:m04_starter.dev',
            'done': 'the `.dev` command reports no errors and `get` still has no run-time check.',
            'starter': [
                'm04_requires/starter/src/lib.rt',
            ],
            'errors': "error: `get` has goals that its tactic doesn't prove\n --> learn/course/m04_requires/starter/src/lib.rt:9:1\n    goal in_bounds-xs, line 12 : args.i < (length args.xs.now)",
            'hints': [
                'The goal is the precondition, without `args.`.',
                'Check `xs.len() > 0`.',
            ],
            'solution': [
                'm04_requires/src/lib.rt',
            ],
        },
    },
    {
        'id': 'm5',
        'dir': 'm05_mut',
        'title': 'Mutable references',
        'body': [
            ('p', 'For a `&mut` parameter `x`, a clause can use `x.old`, the value on entry, and `x.new`, the value when the borrow ends. This works because the borrow checker rules out aliasing. Raw pointers, and for now some safe code, need proofs by hand; see `docs/BY_HAND.md` in the Rattle repository.'),
        ],
        'exercise': {
            'goal': 'Fix `swap`, then make `bump` stop at 255 and give it a contract.',
            'steps': [
                'The contract of `swap` is correct. Fix the body.',
                'Make `bump` leave 255 unchanged, and add an `ensures` clause for `c.new`.',
            ],
            'cmd': 'bazel run //learn/course/m05_mut/starter:m05_starter.dev',
            'done': 'the `.dev` command reports no errors and `bump` has an `ensures` clause.',
            'starter': [
                'm05_mut/starter/src/lib.rt',
            ],
            'errors': "error: `swap` has goals that its tactic doesn't prove\n --> learn/course/m05_mut/starter/src/lib.rt:7:1\n    goal returns, line 11 : ⟦(a.new ≡ b.old) × (b.new ≡ a.old)⟧ where a = args.a, b = args.b\nerror: `bump` has goals that its tactic doesn't prove\n  --> learn/course/m05_mut/starter/src/lib.rt:15:1\n    goal overflow_add-c, line 16 : (args.c.old + 1) < (2 ^ 8)",
            'hints': [
                'Save `*a` in a local before overwriting it.',
                '`c.new ≡ min (c.old + 1) 255`.',
            ],
            'solution': [
                'm05_mut/src/lib.rt',
            ],
        },
    },
    {
        'id': 'm6',
        'dir': 'm06_loops',
        'title': 'Loop invariants and measures',
        'body': [
            ('p', 'A loop needs an invariant: a fact that holds at the start of every iteration. In a `#[total]` function, a `while` loop or a `loop` also needs a measure, a number that decreases each iteration. A `for` loop over a slice usually does not. Both go in `proofs/Invariants.antt`.'),
            ('p', 'The spec defines `occurrences` by cases on the list. `[]` is the empty list, and `x ∷ rest` has first element `x`. `eqb x key` is `x == key`.'),
            ('files', [
                'm06_loops/starter/src/lib.rt',
                'm06_loops/specs/Lib.antt',
            ]),
            ('h', 'proofs/Invariants.antt'),
            ('list', [
                'The header, the imports and `{𝓁}` are boilerplate. Copy them as they are.',
                '`abbrev pub count_equal {𝓁} : count_equal-given {𝓁, _}` declares the invariants of `count_equal`. The build generates the type.',
                '`record { loop-x = ..; }` has one field per loop, named after its `for` variable or the first variable in its condition. A measure is a field such as `loop-i-measure`.',
                '`λ now. P` maps the loop state to a fact. `now.count` is the variable `count`, and `now.x-iterator` is the part of the slice not yet visited. A `&` parameter is `now.xs.now` in an invariant and `now.xs` in a measure.',
                '`(j : ℕ) → P` means `P` for every `j`. `≢` is not equal.',
            ]),
            ('p', 'Of the variables a loop changes, the build knows only what the invariant states, inside the loop and after it. Any bound needed to rule out overflow has to be part of the invariant.'),
            ('files', [
                'm06_loops/starter/proofs/Invariants.antt',
            ]),
        ],
        'exercise': {
            'goal': 'Only the proofs need changes. The first build reports two errors, and a third appears after both are fixed.',
            'steps': [
                'Add a bound on `now.count` to `loop-x`, with `×`.',
                'Add `loop-i-measure` to `find`.',
                'Prove the remaining goal, `returns-clause-miss`, in `proofs/Lib.antt`. The error shows the declaration to add.',
            ],
            'cmd': 'bazel run //learn/course/m06_loops/starter:m06_starter.dev',
            'done': 'the `.dev` command reports no errors.',
            'starter': [
                'm06_loops/starter/proofs/Lib.antt',
            ],
            'errors': "error: missing field(s) of `find-given`: loop-i-measure\n  --> learn/course/m06_loops/starter/proofs/Invariants.antt:27:8\nerror: `count_equal` has goals that its tactic doesn't prove\n  --> learn/course/m06_loops/starter/src/lib.rt:11:1\n    goal overflow_add-count, line 17 : (loop-x.count + 1) < (address_space target)\n\nand, once both are fixed:\n\nerror: `find` has goals that its tactic doesn't prove\n    goal returns-clause-miss, line 36 : ⟦result ≡ None → (i : ℕ) → item_at xs.now i ≢ Some key⟧ …\n    otherwise answer each goal in proofs/, like this:\n      pub find-returns-clause-miss {𝓁} : find-returns-clause-miss-goal {𝓁}",
            'hints': [
                '`address_space target` in the goal is `usize::MAX + 1`. A bound that works is `now.count + length now.x-iterator ≤ length now.xs.now`, because `count` grows by at most one per element visited.',
                '`loop-i-measure = λ now. length now.xs - now.i;`',
                'Goal types are in the generated module `Rattle.<target>.crate.needs`, where `<target>` is the Bazel target name, here `m06_starter`. Add `from Rattle.m06_starter.crate.needs use find-returns-clause-miss-goal` to the imports. Then add `pub find-returns-clause-miss {𝓁} : find-returns-clause-miss-goal {𝓁}` and `find-returns-clause-miss known _ i found = grind (elements, known.loop-i.invariant i)`. In the proof, `known` holds the facts at that point and `i` is the index from the clause. `grind` searches using the facts it is given. The invariant is needed at index `i`, which the tactic cannot choose.',
            ],
            'solution': [
                'm06_loops/proofs/Invariants.antt',
                'm06_loops/proofs/Lib.antt',
            ],
            'solution_note': 'The solution crate is `m06_loops`, so it imports `Rattle.m06_loops.crate.needs`.',
        },
    },
    {
        'id': 'm7',
        'dir': 'm07_lemmas',
        'title': 'Lemmas by induction',
        'body': [
            ('p', 'This crate calls `count_equal` from the module 6 solution twice. The contract of `count_in_both` is about `occurrences key (a ++ b)`, where `++` joins lists. Proving it needs a fact about `occurrences` and `++` for all lists, which takes induction, and tactics do not do induction.'),
            ('p', 'A lemma is a named proof whose type is its statement. A proof by induction on a list has a case for `[]` and a case for `x ∷ xs` that calls itself on `xs`:'),
            ('snippet', 'm07_lemmas/proofs/Lib.antt', '-- A worked example', 'proofs/Lib.antt'),
            ('p', '`pub ruleset default_tactic = (auto, ..)` lists the facts the default tactic may use for every goal. `auto` is the standard set, and the `use auto as default_tactic` line in earlier modules is the same as `(auto)`. A lemma added to the list must be `pub` and defined above that line.'),
        ],
        'exercise': {
            'goal': 'Prove two lemmas and add them to the rule set.',
            'steps': [
                'For `returns`, relate `occurrences key (xs ++ ys)` to the counts in `xs` and `ys`.',
                'For `overflow_add-result`, show that `occurrences key xs` is at most `length xs`.',
            ],
            'cmd': 'bazel run //learn/course/m07_lemmas/starter:m07_starter.dev',
            'done': 'the `.dev` command reports no errors.',
            'starter': [
                'm07_lemmas/starter/src/lib.rt',
                'm07_lemmas/starter/proofs/Lib.antt',
            ],
            'errors': "error: `count_in_both` has goals that its tactic doesn't prove\n  --> learn/course/m07_lemmas/starter/src/lib.rt:10:1\n    goal overflow_add-result, line 13 : (count_equal.result + count_equal-2.result) < (address_space target)\n    goal returns, line 13 : ⟦result ≡ specs.occurrences key (a.now ++ b.now)⟧ where a = args.a, b = args.b, key = args.key, result = count_equal.result + count_equal-2.result",
            'hints': [
                '`(key : ℕ) (xs ys : List ℕ) → occurrences key (xs ++ ys) ≡ occurrences key xs + occurrences key ys`.',
                'The second lemma has the same shape, with `≤`.',
                'Both proofs follow `length-append`: `lemma _ [] .. = grind` and `lemma key (x ∷ xs) .. = grind (lemma key xs ..)`. Here `..` stands for the remaining arguments, if there are any.',
            ],
            'solution': [
                'm07_lemmas/proofs/Lib.antt',
            ],
        },
    },
    {
        'id': 'm8',
        'dir': 'm08_pitfalls',
        'title': 'Contracts that prove too little',
        'body': [
            ('p', 'A contract can be proved and still say less than intended, and the build does not warn about it. This starter builds, but each function contradicts its doc comment, for one of three reasons described in `docs/THREAT_MODEL_DETAILS.md`:'),
            ('list', [
                'A constant in a clause pattern binds a new variable. In Rust, the pattern `Some(LIMIT)` compares with the constant. In a clause, `Some LIMIT` matches any `Some`.',
                'Subtraction on natural numbers stops at 0.',
                '`result ≤ 255` holds for every `u8`.',
            ]),
            ('p', "`elim x [ pattern ↦ P | .. ]` is a `match` in a clause, and `types.LIMIT` is the constant `LIMIT`. To test a contract, break the body and check that the build fails. A real case is described in [Three bugs in Anthropic's verified Rattle parser](https://modulovalue.com/blog/bugs-in-a-verified-parser/)."),
        ],
        'exercise': {
            'goal': 'Make each contract say what its doc comment says, then fix the body.',
            'steps': [
                'Rewrite a contract and rerun the command. If the build still accepts the old body, the contract is still too weak.',
                'Fix the body.',
            ],
            'cmd': 'bazel run //learn/course/m08_pitfalls/starter:m08_starter.dev',
            'done': 'each contract matches its doc comment and the `.dev` command reports no errors.',
            'starter': [
                'm08_pitfalls/starter/src/lib.rt',
            ],
            'errors': "INFO: Build completed successfully\n\nand, with contracts that say what the doc comments say (trimmed):\n\nerror: `cap` has goals that its tactic doesn't prove\n      -- … at `known.args.x` = `11`, `known.if-x-ge10.value` = `std.Option.some 11`\nerror: `distance` has goals that its tactic doesn't prove\nerror: `half_up` has goals that its tactic doesn't prove",
            'errors_label': 'What the build prints for the starter, and after the contracts are fixed',
            'hints': [
                'For `cap`, bind a variable and compare it: `Some v ↦ (v ≡ types.LIMIT) × ..`.',
                'For `distance`, `max a b - min a b` does not go below zero.',
                'For `half_up`, state the value: `result ≡ (x + 1) / 2`.',
            ],
            'solution': [
                'm08_pitfalls/src/lib.rt',
            ],
        },
    },
    {
        'id': 'm9',
        'dir': 'm09_types',
        'title': 'Type invariants and models',
        'body': [
            ('p', 'A `ghost` field states an invariant of a type. Code that creates or changes a value must prove it, and code that has a value may assume it.'),
            ('p', '`ghost even: { n % 2 ≡ 0 }` exists only in proofs. `impl Model for Even` says how contracts see the type: `ghost Value = { ℕ }` makes it a number, and `ghost Even = { λ n. n }` computes that number from the fields. In errors, `fields_of-self.n` is the field `n`.'),
        ],
        'exercise': {
            'goal': 'Replace `bump` with `add_two` and extend the contract of `get`.',
            'steps': [
                'Remove `bump`, which cannot keep the number even.',
                'Add `pub fn add_two(&mut self)` with the clauses of `bump`, using 2 instead of 1. Module 10 calls it.',
                'Add `ensures even { result % 2 ≡ 0 }` to `get`.',
            ],
            'cmd': 'bazel run //learn/course/m09_types/starter:m09_starter.dev',
            'done': 'the `.dev` command reports no errors.',
            'starter': [
                'm09_types/starter/src/lib.rt',
            ],
            'errors': "error: `impl-Even-bump` has goals that its tactic doesn't prove\n  --> learn/course/m09_types/starter/src/lib.rt:34:5\n    goal invariant_of-self, line 38 : Even-invariant-Even-as-written (fields_of-self.n + 1)\n      -- at `Prim.Native.Nat.◌%◌ (Prim.Native.Nat.◌+◌ known.fields_of-self.n 1) 2` = `1`, `known.fields_of-self.n` = `0`",
            'hints': [
                '`add_two` needs `requires { self.old + 2 < 256 }` and `ensures { self.new ≡ self.old + 2 }`.',
                'Methods on `&self` may assume the invariant.',
            ],
            'solution': [
                'm09_types/src/lib.rt',
            ],
        },
    },
    {
        'id': 'm10',
        'dir': 'm10_capstone',
        'title': 'A program from verified parts',
        'body': [
            ('p', 'This crate has a `main` in the Rust dialect that uses the solution crates of modules 6, 7 and 9.'),
            ('files', [
                'm10_capstone/BUILD.bazel',
                'm10_capstone/src/main.rs',
            ]),
            ('p', '`add_two` has a `requires` clause, so `main` must prove it, even in a `.rs` file. Without `proofs/` the build fails:'),
            ('out', "error: `main` has goals that proofs/ doesn't answer\n --> learn/course/m10_capstone/src/main.rs:8:1\n    goal add_two-requires, line 21 : ⟦self.old + 2 < 256⟧ where self = { old = new-e.result; new = borrow-add_two.new; }\n    goal add_two-2-requires, line 22 : ⟦self.old + 2 < 256⟧ where self = { old = borrow-add_two.new; new = borrow-add_two-2.new; }"),
            ('p', 'A `proofs/Lib.antt` that enables the default tactic is enough:'),
            ('files', [
                'm10_capstone/proofs/Lib.antt',
            ]),
            ('cmd', 'bazel run //learn/course/m10_capstone'),
            ('out', '3 appears 3 times in the morning\n3 appears 4 times all day\nfirst 9 is at index 3\neven number: 4', 'Output'),
        ],
        'exercise': {
            'goal': 'Three optional extensions. Step 1 cannot build. The other two are complete when `bazel run //learn/course/m10_capstone` builds and runs.',
            'steps': [
                'Call `e.add_two()` 200 times in a loop. Why can no proof make this build?',
                'Add `count_greater(xs: &[u32], limit: u32) -> usize` to `m06_loops`: the code in `src/lib.rt`, a spec in `specs/Lib.antt` based on `occurrences`, and an invariant in `proofs/Invariants.antt` based on the one for `count_equal`. Call it from `main`.',
                'Move one of your own functions into a new verified crate. Copy `m03_contracts/` without its `starter/` folder, rename the target in `BUILD.bazel`, and add its label to the `deps` of this binary.',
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
    stage = _where[m["id"]]
    return f'''<section class="pane" id="{m["id"]}">
<p class="kick">Module {n} · {html.escape(stage)}</p>
<h2>{inline(m["title"])}</h2>
{"".join(blocks)}
<div class="ex">{"".join(exb)}</div>
{pager(m["id"])}
</section>'''


# The sidebar: the modules in four stages.
STAGES = [
    ("Introduction", ["m1", "m2"]),
    ("Stating behaviour", ["m3", "m4", "m5"]),
    ("Writing proofs", ["m6", "m7"]),
    ("Specs and programs", ["m8", "m9", "m10"]),
]
_num = {m["id"]: (i + 1, m) for i, m in enumerate(MODULES)}
_where = {mid: name for name, rows in STAGES for mid in rows}
assert sorted(x for _, rows in STAGES for x in rows) == sorted(_num), "every module in exactly one stage"
steps = "".join(
    f'<p class="sg">{html.escape(name)}</p>'
    + "".join(f'<a href="#{mid}"><span class="sn">{_num[mid][0]}</span>{inline(_num[mid][1]["title"])}</a>' for mid in rows)
    for name, rows in STAGES
)
ORDER = [("setup", "Setup")] + [(m["id"], f'{i + 1}. {m["title"]}') for i, m in enumerate(MODULES)] + [("next", "Summary")]


def pager(pid):
    i = [x for x, _ in ORDER].index(pid)
    prev = f'<a class="pg" href="#{ORDER[i - 1][0]}"><small>Previous</small>{inline(ORDER[i - 1][1])}</a>' if i else "<span></span>"
    nxt = f'<a class="pg nx" href="#{ORDER[i + 1][0]}"><small>Next</small>{inline(ORDER[i + 1][1])}</a>' if i + 1 < len(ORDER) else ""
    return f'<nav class="pager" aria-label="Previous and next">{prev}{nxt}</nav>'


links = "".join(f'<a href="#{m["id"]}" title="{html.escape(m["title"])}">{i + 1}</a>' for i, m in enumerate(MODULES))
body = "\n".join(module_html(i + 1, m) for i, m in enumerate(MODULES))
pager_setup, pager_next = pager("setup"), pager("next")

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rattle for Rust developers</title>
<meta name="claude:search" content="A step-by-step course that teaches Rattle, a verified Rust-like language, to Rust developers. Ten modules go from plain Rust to contracts, loop invariants, lemmas and type invariants, each with a worked example, a failing starter exercise, the real compiler output, hints and a verified solution. Dark plum page with a syllabus sidebar; one module is shown at a time, with previous and next links, like a documentation site.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;500&family=Inter:wght@400;600&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:dark;--bg:#1a0f1f;--ink:#fff;--soft:#d9cfe3;--dusk:#8f7aa8;--rose:#ff8fa3;--panel:#241628;--line:#3a2840}}
:root[data-theme=light],:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
html{{scroll-padding-top:calc(var(--hh,52px) + 16px)}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,system-ui,sans-serif;overflow-x:clip}}
a{{color:var(--rose)}}
h1,h2{{font-family:"Inter Tight",Inter,sans-serif;font-weight:300;line-height:1.1;margin:0}}
h2{{font-size:clamp(26px,3vw,34px);margin-bottom:12px}}
h3{{font:500 19px/1.25 "Inter Tight",Inter,sans-serif;margin:0 0 6px;color:var(--rose)}}
h3.sub{{color:#fff;font-size:18px;margin:22px 0 2px}}
p,li{{color:var(--soft)}}
p{{margin:10px 0}}
ul,ol{{padding-left:1.3em;margin:10px 0}}
li+li{{margin-top:4px}}
code{{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:.88em;overflow-wrap:anywhere}}
p code,li code,summary code,td code,small code{{background:#2e1d33;padding:1px 5px;border-radius:4px;color:#fff}}
.bar{{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line)}}
.top{{padding:10px max(16px,3vw)}}
.top .in{{max-width:1240px;margin:0 auto;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 16px}}
h1{{font-size:24px;font-weight:500}}
h1 a{{color:#fff;text-decoration:none}}
.top p{{margin:0;font-size:14px;color:var(--dusk)}}
.shell{{max-width:1240px;margin:0 auto;display:grid;grid-template-columns:250px minmax(0,1fr);gap:clamp(20px,3vw,48px);padding:0 max(16px,3vw)}}
.side{{position:sticky;top:var(--hh,52px);align-self:start;max-height:calc(100vh - var(--hh,52px));overflow-y:auto;padding:18px 0 24px;font-size:14px}}
.side a{{display:flex;gap:8px;align-items:baseline;padding:6px 10px;border-radius:8px;color:var(--soft);text-decoration:none;line-height:1.3}}
.side a:hover,.side a:focus-visible{{background:var(--panel);color:#fff;outline:none}}
.side a[aria-current]{{background:var(--panel);color:#fff;box-shadow:inset 2px 0 0 var(--rose)}}
.sn{{flex:none;width:1.6em;color:var(--rose);font-weight:600}}
.sg{{margin:14px 10px 4px;font-size:12.5px;font-weight:600;color:var(--dusk)}}
.mbar{{display:none}}
main{{padding:22px 0 40px;max-width:820px}}
.pane+.pane{{border-top:1px solid var(--line);margin-top:32px;padding-top:24px}}
.js .pane+.pane{{border:0;margin:0;padding:0}}
.kick{{margin:0 0 4px;font-size:13px;color:var(--dusk);font-weight:600}}
.code,.out{{margin:12px 0;border-radius:10px;overflow:hidden;border:1px solid var(--line)}}
.ch,.oh{{display:flex;justify-content:space-between;align-items:center;gap:8px;background:#2a1a30;padding:3px 6px 3px 12px;font-size:13px;color:var(--dusk)}}
.oh{{background:#3a1d2a;color:var(--rose);padding:7px 12px}}
pre{{margin:0;padding:12px 14px;overflow:auto;max-height:26em;background:#140b18;line-height:1.45}}
pre code{{font-size:13px;color:#f3edf7;overflow-wrap:normal;white-space:pre}}
.out pre{{background:#1d0d16}}
.out pre code{{color:#ffd5dd}}
.cp{{font:600 13px Inter,sans-serif;color:#fff;background:transparent;border:1px solid var(--line);border-radius:6px;min-height:32px;min-width:60px;cursor:pointer}}
.cp:hover,.cp:focus-visible{{border-color:var(--rose);outline:none}}
.ex{{background:var(--panel);border-radius:12px;padding:16px clamp(14px,2vw,22px);margin-top:22px}}
.goal{{font-size:17px;color:#fff;margin-top:0}}
.note{{font-size:14px;color:var(--dusk)}}
.done{{background:#2e1d33;border-radius:8px;padding:8px 12px;color:#fff}}
details{{margin:10px 0;border:1px solid var(--line);border-radius:10px;padding:0 12px;background:#1f1224}}
summary{{cursor:pointer;min-height:44px;display:flex;align-items:center;font-weight:600;color:#fff}}
summary:focus-visible{{outline:2px solid var(--rose);border-radius:6px}}
details[open]{{padding-bottom:10px}}
table{{border-collapse:collapse;width:100%;font-size:14.5px;margin:10px 0}}
th,td{{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;color:var(--soft)}}
th{{color:var(--dusk);font-weight:600}}
td:first-child{{color:#fff}}
.pager{{display:flex;justify-content:space-between;gap:12px;margin-top:28px}}
.pg{{display:grid;padding:10px 14px;border:1px solid var(--line);border-radius:10px;text-decoration:none;color:#fff;font-weight:600;min-height:44px;max-width:48%}}
.pg small{{font-weight:400;color:var(--dusk);font-size:12.5px}}
.pg.nx{{text-align:right;margin-left:auto}}
.pg:hover,.pg:focus-visible{{border-color:var(--rose);outline:none}}
@media(max-width:900px){{
.shell{{grid-template-columns:minmax(0,1fr)}}
.side{{display:none}}
.mbar{{display:flex;gap:2px;overflow-x:auto;border-top:1px solid var(--line);padding:2px max(16px,3vw)}}
.mbar a{{flex:none;min-width:44px;min-height:44px;display:grid;place-items:center;padding:0 8px;color:var(--soft);text-decoration:none;font-weight:600;border-radius:8px}}
.mbar a[aria-current]{{color:var(--rose);background:var(--panel)}}
main{{padding-top:16px}}
.top{{padding:8px max(16px,3vw) 2px}}
h1{{font-size:18px}}
.top p{{display:none}}
}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:8px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--dusk)}}}}
</style>
<script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script>
</head>
<body>
<div class="bar"><header class="top"><div class="in"><h1><a href="#setup">Rattle for Rust developers</a></h1><p><a href="https://github.com/dagoonline/rattle-for-rustaceans">Exercises on GitHub</a>. Not affiliated with Anthropic.</p></div></header>
<nav class="mbar" aria-label="Modules"><a href="#setup">Setup</a>{links}<a href="#next">Summary</a></nav></div>
<div class="shell">
<nav class="side" aria-label="Syllabus"><a href="#setup">Setup</a>{steps}<p class="sg">Wrap-up</p><a href="#next">Summary</a></nav>
<main>
<section class="pane" id="setup">
<p class="kick">Before module 1</p>
<h2>Setup</h2>

<p>You need the Rattle compiler, built from source. Follow <a href="https://github.com/anthropics/rattle/tree/main/rattle#getting-started">Getting started</a> in the Rattle repository. The course was verified at commit <code>3237c14</code>.</p>
<p>Clone the exercises into <code>learn/course</code> inside the <code>rattle/</code> folder. The build labels, <code>//learn/course/...</code>, assume that path.</p>
{code("cd rattle   # the rattle/ folder inside your checkout, next to build/" + chr(10) + "git clone https://github.com/dagoonline/rattle-for-rustaceans.git learn/course" + chr(10) + "bazel build //learn/course/...   # verifies every solution", "Get the exercises")}
<p>Clauses, specs and proofs are written in AnTT, the proof assistant that comes with Rattle. A crate keeps them in separate folders:</p>
<table class="stack"><thead><tr><th>Path</th><th>Holds</th></tr></thead><tbody>
<tr><td><code>src/</code></td><td>Code and contracts, <code>.rt</code> (or <code>.rs</code> for the Rust dialect)</td></tr>
<tr><td><code>specs/</code></td><td>AnTT definitions that contracts use</td></tr>
<tr><td><code>proofs/</code></td><td>AnTT proofs, invariants and lemmas</td></tr>
<tr><td><code>BUILD.bazel</code></td><td>A <code>rattle_library</code> or <code>rattle_binary</code></td></tr>
</tbody></table>
{cmd("bazel build //learn/course/...                                  # every solution, fully verified" + chr(10) + "bazel run //learn/course/m03_contracts/starter:m03_starter.dev    # one exercise, fast recheck" + chr(10) + "bazel build //learn/course/m03_contracts/starter:m03_starter      # the same, fully verified")}
<p>Modules 1 to 9 each have a starter crate under <code>starter/</code>. All of them except module 8's fail to build. Edit the starter's files and rerun its <code>.dev</code> command until it reports no errors. The <code>.dev</code> command rechecks only what changed and gives no verdict. <code>bazel build</code> on the same label without <code>.dev</code> is the full check. The first build of any crate also checks Rattle's logic and standard library, which takes about five minutes.</p>

{pager_setup}
</section>
{body}
<section class="pane" id="next">
<p class="kick">After module 10</p>
<h2>Summary</h2>
<table class="stack"><thead><tr><th>Idea</th><th>Rust</th><th>Rattle</th><th>Module</th></tr></thead><tbody>
<tr><td>Panics and termination</td><td>Any function may panic or loop</td><td><code>#[total]</code>: proved never to panic and to return; no IO</td><td>2</td></tr>
<tr><td>Arithmetic and indexing</td><td>Indexing checked at run time; overflow checked in debug builds, wraps in release</td><td>Plain Rattle: proved at build time, no run-time check. Rust dialect: always panics</td><td>2, 4</td></tr>
<tr><td>Dropping values</td><td>Dropped when they go out of scope</td><td>Linear unless <code>Drop</code> or <code>Copy</code></td><td>2</td></tr>
<tr><td>What a function does</td><td>Documentation and tests</td><td><code>ensures</code>, proved for every input that meets <code>requires</code></td><td>3</td></tr>
<tr><td>Preconditions</td><td><code>assert!</code> at run time, or a documented <code>unsafe fn</code></td><td><code>requires</code>, proved by each caller</td><td>4</td></tr>
<tr><td>Mutation</td><td><code>&amp;mut T</code></td><td><code>.old</code> and <code>.new</code> in contracts</td><td>5</td></tr>
<tr><td>Loops</td><td>Tests</td><td>Invariants, and measures in total code</td><td>6</td></tr>
<tr><td>Libraries</td><td>Documentation</td><td>Use their contracts; prove lemmas</td><td>7</td></tr>
<tr><td>Review</td><td>The code and its tests</td><td>Read the contracts, <code>specs/</code>, what they import, and <code>BUILD.bazel</code></td><td>8</td></tr>
<tr><td>Type validity</td><td>Private fields</td><td>Ghost invariants and models</td><td>9</td></tr>
</tbody></table>
<p>In the Rattle repository, <code>tests/programs/cat</code> has contracts about IO, <code>examples/exprc</code> is a verified compiler, <code>docs/REFERENCE.md</code> has the full rules, and <code>skills/rattle/SKILL.md</code> summarises the rules these modules use.</p>
<p class="note">Rattle is an unmaintained research preview with known soundness holes, listed in <code>docs/THREAT_MODEL.md</code>.</p>
{pager_next}
</section>
</main>
</div>
<script>{{
document.documentElement.classList.add('js');
const bar=document.querySelector('.bar');
const barRO=new ResizeObserver(()=>document.documentElement.style.setProperty('--hh',bar.offsetHeight+'px'));barRO.observe(bar);
const panes=[...document.querySelectorAll('.pane')];
const navs=[...document.querySelectorAll('.side a,.mbar a')];
function show(){{
  const t=document.getElementById(decodeURIComponent(location.hash.slice(1)));
  const pane=(t&&t.closest('.pane'))||panes[0];
  for(const p of panes)p.hidden=p!==pane;
  for(const a of navs){{if(a.getAttribute('href')==='#'+pane.id){{a.setAttribute('aria-current','page');a.scrollIntoView({{block:'nearest',inline:'nearest'}})}}else a.removeAttribute('aria-current')}}
  if(t&&t!==pane)t.scrollIntoView();else window.scrollTo(0,0);
  if(pane.id!==shown){{shown=pane.id;track(location.pathname+'#'+pane.id)}}
}}
let shown;
function track(path){{
  const gc=window.goatcounter;
  if(gc&&gc.count)gc.count({{path}});else (window.gcQueue=window.gcQueue||[]).push(path);
}}
addEventListener('hashchange',show);show();
addEventListener('load',()=>setTimeout(show,0));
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
<script data-goatcounter="https://dago.goatcounter.com/count" data-goatcounter-settings='{{"no_onload":true}}'
        async src="//gc.zgo.at/count.js"
        onload="for(const path of window.gcQueue||[])goatcounter.count({{path}})"></script>
</body>
</html>
'''
(ROOT / "index.html").write_text(page)
print("wrote", ROOT / "index.html", len(page), "bytes")
