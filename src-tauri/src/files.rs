use std::{
    fs::{self, File},
    io::{Read, Write},
    path::{Path, PathBuf},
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

/// A file the user opened or saved, so later saves can return to it.
pub struct LinkedFile {
    path: PathBuf,
    content: Vec<u8>,
}

impl LinkedFile {
    pub fn new(path: PathBuf, content: &[u8]) -> Self {
        Self {
            path,
            content: content.into(),
        }
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    pub fn save(&mut self, content: &[u8]) -> Result<(), String> {
        if fs::read(&self.path).ok().as_deref() != Some(self.content.as_slice()) {
            return Err(
                "The local keymap changed outside the app. Open it again before saving.".into(),
            );
        }
        write_file(&self.path, content)?;
        self.content = content.into();
        Ok(())
    }
}

pub fn write_file(path: &Path, content: &[u8]) -> Result<(), String> {
    // Replace the file a link points to, not the link itself.
    let existing = fs::canonicalize(path).ok();
    let path = existing.as_deref().unwrap_or(path);
    let folder = path.parent().ok_or("Choose an output folder.")?;
    let mut temporary = tempfile::NamedTempFile::new_in(folder).map_err(|e| e.to_string())?;
    temporary.write_all(content).map_err(|e| e.to_string())?;
    if existing.is_some() {
        let permissions = fs::metadata(path).map_err(|e| e.to_string())?.permissions();
        temporary
            .as_file()
            .set_permissions(permissions)
            .map_err(|e| e.to_string())?;
    }
    temporary.as_file().sync_all().map_err(|e| e.to_string())?;
    temporary.persist(path).map_err(|e| e.error.to_string())?;
    Ok(())
}
