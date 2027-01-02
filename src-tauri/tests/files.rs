use std::fs;
use zmk_keymap_builder::files::{read_keymap, write_file, LinkedFile};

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

#[test]
fn linked_saves_return_to_the_file_and_stop_after_outside_changes() {
    let folder = tempfile::tempdir().unwrap();
    let path = folder.path().join("내 키맵.keymap");
    fs::write(&path, "first").unwrap();
    let mut linked = LinkedFile::new(path.clone(), b"first");
    linked.save(b"second").unwrap();
    linked.save(b"third").unwrap();
    assert_eq!(read_keymap(&path).unwrap(), "third");

    fs::write(&path, "other").unwrap();
    assert!(linked
        .save(b"fourth")
        .unwrap_err()
        .contains("changed outside"));
    assert_eq!(read_keymap(&path).unwrap(), "other");

    fs::remove_file(&path).unwrap();
    assert!(linked.save(b"fourth").is_err());
    assert!(!path.exists());
}

#[cfg(unix)]
#[test]
fn saving_keeps_links_and_permissions() {
    use std::os::unix::fs::{symlink, PermissionsExt};
    let folder = tempfile::tempdir().unwrap();
    let path = folder.path().join("real.keymap");
    let alias = folder.path().join("alias.keymap");
    fs::write(&path, "first").unwrap();
    fs::set_permissions(&path, fs::Permissions::from_mode(0o644)).unwrap();
    symlink(&path, &alias).unwrap();
    write_file(&alias, b"second").unwrap();
    assert!(fs::symlink_metadata(&alias).unwrap().is_symlink());
    assert_eq!(read_keymap(&path).unwrap(), "second");
    assert_eq!(
        fs::metadata(&path).unwrap().permissions().mode() & 0o777,
        0o644
    );
}
