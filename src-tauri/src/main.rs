#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use base64::{engine::general_purpose::STANDARD, Engine};
use serde_json::{json, Value};
use std::{
    path::{Path, PathBuf},
    process::Command,
    sync::Mutex,
};
use tauri::{AppHandle, Manager};
use tauri_plugin_clipboard_manager::ClipboardExt;
use tauri_plugin_dialog::DialogExt;
use zmk_keymap_builder::{
    bridge::Service,
    files::{read_keymap, write_file, MAX_KEYMAP},
};

struct Desktop {
    command: PathBuf,
    data: PathBuf,
    cache: PathBuf,
    service: Mutex<Option<Service>>,
}

fn call(app: &AppHandle, message: Value) -> Result<Value, String> {
    let desktop = app.state::<Desktop>();
    let mut instance = desktop
        .service
        .lock()
        .map_err(|_| "The keymap service is unavailable.")?;
    if instance.is_none() {
        let mut command = Command::new(&desktop.command);
        command
            .arg("--data")
            .arg(&desktop.data)
            .arg("--cache")
            .arg(&desktop.cache);
        #[cfg(target_os = "macos")]
        {
            let mut paths: Vec<_> = std::env::var_os("PATH")
                .as_deref()
                .map(std::env::split_paths)
                .into_iter()
                .flatten()
                .collect();
            if let Some(home) = std::env::var_os("HOME") {
                paths.push(PathBuf::from(home).join(".docker/bin"));
            }
            paths.extend(
                ["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"].map(PathBuf::from),
            );
            command.env(
                "PATH",
                std::env::join_paths(paths).map_err(|e| e.to_string())?,
            );
        }
        *instance = Some(Service::start(command)?);
    }
    let result = instance.as_mut().unwrap().request(message);
    if result.is_err() {
        *instance = None;
    }
    result
}

fn body(response: Value) -> Result<Value, String> {
    match response["status"].as_u64() {
        Some(200..=299) => Ok(response["body"].clone()),
        _ => Err(response["body"]["error"]
            .as_str()
            .unwrap_or("The keymap service rejected the request.")
            .into()),
    }
}

#[tauri::command]
async fn desktop_request(
    app: AppHandle,
    method: String,
    path: String,
    body: Option<Value>,
) -> Result<Value, String> {
    tauri::async_runtime::spawn_blocking(move || {
        call(&app, json!({"method":method,"path":path,"body":body}))
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn desktop_open_keymap(app: AppHandle) -> Result<Option<Value>, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let Some(selected) = app
            .dialog()
            .file()
            .add_filter("ZMK keymap", &["keymap"])
            .blocking_pick_file()
        else {
            return Ok(None);
        };
        let path = selected.into_path().map_err(|e| e.to_string())?;
        let name = path
            .file_name()
            .and_then(|name| name.to_str())
            .ok_or("Choose a UTF-8 filename.")?;
        Ok(Some(json!({"name":name,"source":read_keymap(&path)?})))
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn desktop_open_project(app: AppHandle) -> Result<Option<Value>, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let Some(selected) = app.dialog().file().blocking_pick_folder() else {
            return Ok(None);
        };
        let folder = selected.into_path().map_err(|e| e.to_string())?;
        body(call(
            &app,
            json!({"method":"POST","path":"/api/projects","folder":folder,"body":{"kind":"local"}}),
        )?)
        .map(Some)
    })
    .await
    .map_err(|e| e.to_string())?
}

fn save(app: &AppHandle, name: &str, content: &[u8]) -> Result<Option<String>, String> {
    if name.is_empty()
        || name.contains(['/', '\\', '\0'])
        || Path::new(name).file_name().and_then(|v| v.to_str()) != Some(name)
    {
        return Err("Invalid output filename.".into());
    }
    let Some(selected) = app.dialog().file().set_file_name(name).blocking_save_file() else {
        return Ok(None);
    };
    let path = selected.into_path().map_err(|e| e.to_string())?;
    write_file(&path, content)?;
    Ok(Some(
        path.file_name()
            .ok_or("The save destination has no filename.")?
            .to_string_lossy()
            .into_owned(),
    ))
}

#[tauri::command]
async fn desktop_save_keymap(
    app: AppHandle,
    name: String,
    source: String,
) -> Result<Option<String>, String> {
    if source.len() > MAX_KEYMAP {
        return Err("Choose a keymap under 1 MiB.".into());
    }
    tauri::async_runtime::spawn_blocking(move || save(&app, &name, source.as_bytes()))
        .await
        .map_err(|e| e.to_string())?
}

#[tauri::command]
async fn desktop_export(app: AppHandle, path: String) -> Result<Option<String>, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let result = body(call(&app, json!({"method":"GET","path":path}))?)?;
        let name = result["name"]
            .as_str()
            .ok_or("This request did not return a file.")?;
        let data = result["data"].as_str().ok_or("The file has no content.")?;
        let content = STANDARD.decode(data).map_err(|e| e.to_string())?;
        save(&app, name, &content)
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
fn desktop_copy(app: AppHandle, text: String) -> Result<(), String> {
    app.clipboard().write_text(text).map_err(|e| e.to_string())
}

fn main() {
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_clipboard_manager::init())
        .setup(|app| {
            let current = std::env::current_exe()?;
            let command = current.with_file_name(if cfg!(windows) {
                "zmk-service.exe"
            } else {
                "zmk-service"
            });
            let data = app.path().app_data_dir()?;
            let cache = app.path().app_cache_dir()?;
            app.manage(Desktop {
                command,
                data,
                cache,
                service: Mutex::new(None),
            });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            desktop_request,
            desktop_open_keymap,
            desktop_open_project,
            desktop_save_keymap,
            desktop_export,
            desktop_copy
        ])
        .build(tauri::generate_context!())
        .expect("could not start ZMK Keymap Builder");
    app.run(|handle, event| {
        if matches!(event, tauri::RunEvent::Exit) {
            let desktop = handle.state::<Desktop>();
            let service = desktop
                .service
                .lock()
                .ok()
                .and_then(|mut entry| entry.take());
            drop(service);
        }
    });
}
