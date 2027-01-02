use std::fs;
use zmk_keymap_builder::files::{read_keymap, write_file};

#[test]
fn reads_and_saves_utf8_from_user_selected_paths() {
    let folder = tempfile::tempdir().unwrap();
    let path = folder.path().join("custom 키맵.keymap");
    write_file(&path, b"first").unwrap();
    write_file(&path, "두 번째".as_bytes()).unwrap();
    assert_eq!(read_keymap(&path).unwrap(), "두 번째");
    assert_eq!(fs::read_dir(folder.path()).unwrap().count(), 1);
}

#[test]
fn rejects_invalid_utf8_and_large_keymaps() {
    let folder = tempfile::tempdir().unwrap();
    let path = folder.path().join("invalid.keymap");
    fs::write(&path, [0xff]).unwrap();
    assert!(read_keymap(&path).unwrap_err().contains("UTF-8"));
    fs::write(&path, vec![b'x'; 1024 * 1024 + 1]).unwrap();
    assert!(read_keymap(&path).unwrap_err().contains("1 MiB"));
}
