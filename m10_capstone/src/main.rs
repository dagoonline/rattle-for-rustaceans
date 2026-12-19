// The capstone: an ordinary Rust `main`, in the dialect, that does the IO and calls crates
// whose functions are verified. The dialect is proved safe; the library calls are proved correct.

use m06_loops::{count_equal, find};
use m07_lemmas::count_in_both;
use m09_types::Even;

fn main() {
    let morning = [3u32, 7, 3, 9, 3];
    let evening = [7u32, 3, 1];

    println!("3 appears {} times in the morning", count_equal(&morning, 3));
    println!("3 appears {} times all day", count_in_both(&morning, &evening, 3));

    match find(&morning, 9) {
        Some(i) => println!("first 9 is at index {}", i),
        None => println!("no 9"),
    }

    let mut e = Even::new();
    e.add_two();
    e.add_two();
    println!("even number: {}", e.get());
}
