#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use base64::{engine::general_purpose::STANDARD, Engine};
use serde_json::{json, Value};
use std::{
    collections::HashMap,
    path::{Path, PathBuf},
    process::Command,
    sync::{
        atomic::{AtomicBool, Ordering},
        Mutex, TryLockError,
    },
};
use tauri::{AppHandle, Manager};
use tauri_plugin_clipboard_manager::ClipboardExt;
use tauri_plugin_dialog::{
    DialogExt, MessageDialogButtons, MessageDialogKind, MessageDialogResult,
};
use zmk_keymap_builder::{
    bridge::Service,
    files::{read_keymap, write_file, LinkedFile, MAX_KEYMAP},
};

struct Desktop {
    command: PathBuf,
    data: PathBuf,
    cache: PathBuf,
    service: Mutex<Option<Service>>,
    links: Mutex<HashMap<usize, LinkedFile>>,
    unsaved: AtomicBool,
    quitting: AtomicBool,
}

/// Keeps the path on this side; the page only receives a number for it.
fn link(app: &AppHandle, path: PathBuf, content: &[u8]) -> Result<usize, String> {
    let desktop = app.state::<Desktop>();
    let mut links = desktop.links.lock().map_err(|e| e.to_string())?;
    let id = links.len();
    links.insert(id, LinkedFile::new(path, content));
    Ok(id)
}

fn file_name(path: &Path) -> Result<String, String> {
    Ok(path
        .file_name()
        .ok_or("The save destination has no filename.")?
        .to_string_lossy()
        .into_owned())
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
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            const CREATE_NO_WINDOW: u32 = 0x0800_0000;
            command.creation_flags(CREATE_NO_WINDOW);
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
        let source = read_keymap(&path)?;
        let id = link(&app, path.clone(), source.as_bytes())?;
        Ok(Some(json!({"name":name,"source":source,"link":id})))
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

fn save(app: &AppHandle, name: &str, content: &[u8]) -> Result<Option<PathBuf>, String> {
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
    Ok(Some(path))
}

#[tauri::command]
async fn desktop_save_keymap(
    app: AppHandle,
    name: String,
    source: String,
    link_id: Option<usize>,
) -> Result<Option<Value>, String> {
    if source.len() > MAX_KEYMAP {
        return Err("Choose a keymap under 1 MiB.".into());
    }
    tauri::async_runtime::spawn_blocking(move || {
        if let Some(id) = link_id {
            let desktop = app.state::<Desktop>();
            let mut links = desktop.links.lock().map_err(|e| e.to_string())?;
            let linked = links.get_mut(&id).ok_or("Open the local keymap again.")?;
            linked.save(source.as_bytes())?;
            return Ok(Some(json!({"name":file_name(linked.path())?,"link":id})));
        }
        let Some(path) = save(&app, &name, source.as_bytes())? else {
            return Ok(None);
        };
        let saved = file_name(&path)?;
        let id = link(&app, path, source.as_bytes())?;
        Ok(Some(json!({"name":saved,"link":id})))
    })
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
        save(&app, name, &content)?
            .map(|path| file_name(&path))
            .transpose()
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
fn desktop_copy(app: AppHandle, text: String) -> Result<(), String> {
    app.clipboard().write_text(text).map_err(|e| e.to_string())
}

#[tauri::command]
fn desktop_unsaved(app: AppHandle, unsaved: bool) {
    app.state::<Desktop>()
        .unsaved
        .store(unsaved, Ordering::SeqCst);
}

fn quit_warning(app: &AppHandle) -> Option<String> {
    let desktop = app.state::<Desktop>();
    // A held lock means a request such as an import or image setup is still running.
    let state = match desktop.service.try_lock() {
        Err(TryLockError::WouldBlock) => Some("busy"),
        Err(TryLockError::Poisoned(_)) => None,
        Ok(service) => service.is_some().then_some("running"),
    };
    let activity = match state {
        Some("running") => call(
            app,
            json!({"method":"GET","path":"/api/desktop/activity","body":null}),
        )
        .and_then(body)
        .ok()
        .and_then(|value| value["activity"].as_str().map(str::to_owned)),
        other => other.map(str::to_owned),
    };
    let mut warnings = Vec::new();
    if desktop.unsaved.load(Ordering::SeqCst) {
        warnings.push("You have unsaved changes. They will be lost.");
    }
    match activity.as_deref() {
        Some("building") => warnings.push("A firmware build is running. It will be stopped."),
        Some("installing") => {
            warnings.push("The build tools are being installed. Installation will be stopped.")
        }
        Some("busy") => warnings.push("An operation is still running. It may not finish."),
        _ => {}
    }
    (!warnings.is_empty()).then(|| warnings.join("\n\n"))
}

fn request_quit(app: &AppHandle) {
    if app.state::<Desktop>().quitting.swap(true, Ordering::SeqCst) {
        return;
    }
    let app = app.clone();
    std::thread::spawn(move || {
        let quit = quit_warning(&app).is_none_or(|warning| {
            const QUIT: &str = "Quit Anyway";
            const CANCEL: &str = "Cancel";
            // Windows reports Esc and the close button as the second button.
            let (first, second) = if cfg!(windows) {
                (QUIT, CANCEL)
            } else {
                (CANCEL, QUIT)
            };
            let mut dialog = app.dialog().message(warning);
            if let Some(window) = app.get_webview_window("main") {
                dialog = dialog.parent(&window);
            }
            dialog
                .title("Quit ZMK Keymap Builder?")
                .kind(MessageDialogKind::Warning)
                .buttons(MessageDialogButtons::OkCancelCustom(
                    first.into(),
                    second.into(),
                ))
                .blocking_show_with_result()
                == MessageDialogResult::Custom(QUIT.into())
        });
        if quit {
            app.exit(0);
        } else {
            app.state::<Desktop>()
                .quitting
                .store(false, Ordering::SeqCst);
        }
    });
}

/// The predefined Quit item ends the process without an event that can be canceled.
#[cfg(target_os = "macos")]
fn menu(app: &AppHandle) -> tauri::Result<tauri::menu::Menu<tauri::Wry>> {
    use tauri::menu::{Menu, MenuItem};
    let menu = Menu::default(app)?;
    if let Some(submenu) = menu.items()?.first().and_then(|item| item.as_submenu()) {
        if let Some(last) = submenu.items()?.len().checked_sub(1) {
            submenu.remove_at(last)?;
        }
        submenu.append(&MenuItem::with_id(
            app,
            "quit",
            "Quit ZMK Keymap Builder",
            true,
            Some("CmdOrCtrl+Q"),
        )?)?;
    }
    Ok(menu)
}

fn main() {
    let builder = tauri::Builder::default();
    #[cfg(target_os = "macos")]
    let builder = builder.menu(menu).on_menu_event(|app, event| {
        if event.id() == "quit" {
            request_quit(app);
        }
    });
    let app = builder
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                api.prevent_close();
                request_quit(window.app_handle());
            }
        })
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
                links: Mutex::new(HashMap::new()),
                unsaved: AtomicBool::new(false),
                quitting: AtomicBool::new(false),
            });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            desktop_request,
            desktop_open_keymap,
            desktop_open_project,
            desktop_save_keymap,
            desktop_export,
            desktop_copy,
            desktop_unsaved
        ])
        .build(tauri::generate_context!())
        .expect("could not start ZMK Keymap Builder");
    app.run(|handle, event| {
        if matches!(event, tauri::RunEvent::Exit) {
            let desktop = handle.state::<Desktop>();
            // The service also stops when this process closes its input.
            let service = desktop
                .service
                .try_lock()
                .ok()
                .and_then(|mut entry| entry.take());
            drop(service);
        }
    });
}
