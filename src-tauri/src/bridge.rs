//! The desktop service is reachable only over the inherited process pipes.
use serde_json::Value;
use std::{
    io::{BufRead, BufReader, Read, Write},
    process::{Child, ChildStdin, ChildStdout, Command, Stdio},
    thread,
    time::{Duration, Instant},
};

const MAX_FRAME: u64 = 24 * 1024 * 1024;

pub struct Service {
    child: Child,
    input: Option<ChildStdin>,
    output: BufReader<ChildStdout>,
    next_id: u64,
}

impl Service {
    pub fn start(mut command: Command) -> Result<Self, String> {
        let mut child = command
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit())
            .spawn()
            .map_err(|error| format!("Could not start the keymap service: {error}"))?;
        let input = child.stdin.take().expect("service stdin is piped");
        let output = BufReader::new(child.stdout.take().expect("service stdout is piped"));
        Ok(Self {
            child,
            input: Some(input),
            output,
            next_id: 1,
        })
    }

    pub fn request(&mut self, mut message: Value) -> Result<Value, String> {
        let id = self.next_id;
        self.next_id += 1;
        message
            .as_object_mut()
            .ok_or("Invalid desktop request.")?
            .insert("id".into(), id.into());
        let input = self.input.as_mut().ok_or("The keymap service is closed.")?;
        serde_json::to_writer(&mut *input, &message).map_err(|e| e.to_string())?;
        input
            .write_all(b"\n")
            .and_then(|()| input.flush())
            .map_err(|e| e.to_string())?;
        let mut line = Vec::new();
        self.output
            .by_ref()
            .take(MAX_FRAME)
            .read_until(b'\n', &mut line)
            .map_err(|e| e.to_string())?;
        if line.last() != Some(&b'\n') {
            return Err("The keymap service stopped or returned an oversized response.".into());
        }
        let response: Value = serde_json::from_slice(&line).map_err(|e| e.to_string())?;
        if response["id"].as_u64() != Some(id) {
            return Err("The keymap service returned an unexpected response.".into());
        }
        Ok(response)
    }
}

impl Drop for Service {
    fn drop(&mut self) {
        self.input.take();
        let deadline = Instant::now() + Duration::from_secs(6);
        while Instant::now() < deadline {
            if self.child.try_wait().ok().flatten().is_some() {
                return;
            }
            thread::sleep(Duration::from_millis(40));
        }
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}
