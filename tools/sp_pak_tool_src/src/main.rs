use std::env;
use std::fs::{self, File};
use std::io::{BufReader, BufWriter};
use std::path::Path;
use std::process;
use walkdir::WalkDir;

fn parse_aes_key(hex_str: &str) -> aes::Aes256 {
    use aes::cipher::KeyInit;
    let clean = hex_str
        .trim()
        .strip_prefix("0x")
        .or_else(|| hex_str.trim().strip_prefix("0X"))
        .unwrap_or(hex_str.trim());
    let bytes = hex::decode(clean).expect("invalid hex AES key");
    aes::Aes256::new_from_slice(&bytes).expect("AES key must be 32 bytes")
}

fn cmd_pack(src_dir: &str, out_pak: &str, mount_point: &str, aes_hex: Option<&str>) {
    let mut builder = repak::PakBuilder::new().compression(vec![repak::Compression::Zlib]);
    if let Some(k) = aes_hex {
        builder = builder.key(parse_aes_key(k));
    }
    let out_file = File::create(out_pak).expect("failed to create output pak");
    let mut writer = builder.writer(
        BufWriter::new(out_file),
        repak::Version::V11,
        mount_point.to_string(),
        None,
    );

    let root = Path::new(src_dir);
    let mut count = 0usize;
    for entry in WalkDir::new(root).into_iter().filter_map(Result::ok) {
        if !entry.file_type().is_file() {
            continue;
        }
        let rel = entry
            .path()
            .strip_prefix(root)
            .expect("strip_prefix failed")
            .to_string_lossy()
            .replace('\\', "/");
        let data = fs::read(entry.path()).expect("failed to read input file");
        writer
            .write_file(&rel, true, data)
            .expect("failed to write entry to pak");
        count += 1;
    }
    writer.write_index().expect("failed to write pak index");
    println!("Packed {count} file(s) -> {out_pak} (mount={mount_point})");
}

fn cmd_unpack(pak_path: &str, out_dir: &str, aes_hex: Option<&str>) {
    let mut builder = repak::PakBuilder::new();
    if let Some(k) = aes_hex {
        builder = builder.key(parse_aes_key(k));
    }
    let mut reader = BufReader::new(File::open(pak_path).expect("failed to open pak"));
    let pak = builder
        .reader(&mut reader)
        .expect("repak failed to parse pak");
    let root = Path::new(out_dir);
    let mut count = 0usize;
    for f in pak.files() {
        let rel = f.trim_start_matches('/');
        let dest = root.join(rel);
        if let Some(parent) = dest.parent() {
            fs::create_dir_all(parent).expect("failed to create dir");
        }
        let bytes = pak.get(&f, &mut reader).expect("failed to read entry");
        fs::write(&dest, bytes).expect("failed to write unpacked file");
        count += 1;
    }
    println!("Unpacked {count} file(s) -> {out_dir}");
}

fn cmd_verify(pak_path: &str, aes_hex: Option<&str>) {
    let mut builder = repak::PakBuilder::new();
    if let Some(k) = aes_hex {
        builder = builder.key(parse_aes_key(k));
    }
    let mut reader = BufReader::new(File::open(pak_path).expect("failed to open pak"));
    let pak = builder
        .reader(&mut reader)
        .expect("repak failed to parse pak");
    let files = pak.files();
    println!(
        "Verified OK: version={:?} mount={} files={}",
        pak.version(),
        pak.mount_point(),
        files.len()
    );
    for f in &files {
        let bytes = pak.get(f, &mut reader).expect("failed to read entry back");
        println!("  - {f} ({} bytes)", bytes.len());
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 3 {
        eprintln!("Usage:");
        eprintln!("  sp_pak_tool pack <src_dir> <out_pak> <mount_point> [aes_hex]");
        eprintln!("  sp_pak_tool unpack <pak_path> <out_dir> [aes_hex]");
        eprintln!("  sp_pak_tool verify <pak_path> [aes_hex]");
        process::exit(1);
    }
    match args[1].as_str() {
        "pack" => {
            if args.len() < 5 {
                eprintln!("pack requires <src_dir> <out_pak> <mount_point> [aes_hex]");
                process::exit(1);
            }
            let aes_hex = args.get(5).map(String::as_str);
            cmd_pack(&args[2], &args[3], &args[4], aes_hex);
        }
        "unpack" => {
            if args.len() < 4 {
                eprintln!("unpack requires <pak_path> <out_dir> [aes_hex]");
                process::exit(1);
            }
            let aes_hex = args.get(4).map(String::as_str);
            cmd_unpack(&args[2], &args[3], aes_hex);
        }
        "verify" => {
            let aes_hex = args.get(3).map(String::as_str);
            cmd_verify(&args[2], aes_hex);
        }
        other => {
            eprintln!("Unknown command: {other}");
            process::exit(1);
        }
    }
}
