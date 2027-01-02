use std::{
    fs::File,
    io::{Read, Write},
    path::Path,
};

pub const MAX_KEYMAP: usize = 1024 * 1024;

pub fn read_keymap(path: &Path) -> Result<String, String> {
    let mut bytes = Vec::new();
    File::open(path)
        .map_err(|e| e.to_string())?
        .take((MAX_KEYMAP + 1) as u64)
        .read_to_end(&mut bytes)
        .map_err(|e| e.to_string())?;
    if bytes.len() > MAX_KEYMAP {
        return Err("Choose a keymap under 1 MiB.".into());
    }
    String::from_utf8(bytes).map_err(|_| "The keymap must be a readable UTF-8 file.".into())
}

pub fn write_file(path: &Path, content: &[u8]) -> Result<(), String> {
    let folder = path.parent().ok_or("Choose an output folder.")?;
    let mut temporary = tempfile::NamedTempFile::new_in(folder).map_err(|e| e.to_string())?;
    temporary.write_all(content).map_err(|e| e.to_string())?;
    temporary.as_file().sync_all().map_err(|e| e.to_string())?;
    temporary.persist(path).map_err(|e| e.error.to_string())?;
    Ok(())
}
