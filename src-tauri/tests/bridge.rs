#![cfg(unix)]

use serde_json::json;
use std::process::Command;
use zmk_keymap_builder::bridge::Service;

#[test]
fn service_keeps_a_process_and_preserves_engine_status() {
    let mut command = Command::new("/bin/sh");
    command.arg("-c").arg(
        r#"
        IFS= read -r first
        printf '%s\n' '{"id":1,"status":200,"body":{"projects":[]}}'
        IFS= read -r second
        printf '%s\n' '{"id":2,"status":409,"body":{"error":"Keymap changed."}}'
    "#,
    );
    let mut service = Service::start(command).unwrap();
    let projects = service
        .request(json!({"method":"GET","path":"/api/projects"}))
        .unwrap();
    assert_eq!(projects["body"]["projects"], json!([]));
    let conflict = service
        .request(json!({"method":"PUT","path":"/api/projects/abc/keymap"}))
        .unwrap();
    assert_eq!(conflict["status"], 409);
    assert_eq!(conflict["body"]["error"], "Keymap changed.");
}
