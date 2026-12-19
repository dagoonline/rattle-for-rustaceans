// Plain Rust. A `.rs` file is in the Rust dialect: overflow and bad indices panic,
// every type can be dropped, and no contracts are allowed. Rattle still proves it memory safe.

struct Stats {
    count: usize,
    total: u64,
    longest: String,
}

fn stats(words: &[&str]) -> Stats {
    let mut s = Stats { count: 0, total: 0, longest: String::new() };
    for w in words {
        s.count += 1;
        s.total += w.len() as u64;
        if w.len() > s.longest.len() {
            s.longest = w.to_string();
        }
    }
    s
}

fn shout(words: &[&str]) -> Vec<String> {
    words.iter().map(|w| w.to_uppercase()).collect()
}

fn main() {
    let text = "ownership borrowing lifetimes traits generics";
    let words: Vec<&str> = text.split(' ').collect();
    let s = stats(&words);
    println!("{} words, {} letters, longest: {}", s.count, s.total, s.longest);
    println!("{:?}", shout(&words[..2]));
    println!("{}", words[10]);
}
