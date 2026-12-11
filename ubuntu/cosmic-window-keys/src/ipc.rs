//! The socket between a key press and the daemon.
//!
//! A shortcut runs `cosmic-window-keys next` (or `prev`, `dock N`); that
//! process writes one request to the daemon and exits. The request is the
//! command line, then the shortcut's `XDG_ACTIVATION_TOKEN` (possibly empty),
//! so an app the daemon launches can take focus.

use std::{
    io::{self, Read, Write},
    os::unix::net::{UnixListener, UnixStream},
    path::PathBuf,
    time::Duration,
};

fn socket_path() -> io::Result<PathBuf> {
    let dir = std::env::var_os("XDG_RUNTIME_DIR")
        .ok_or_else(|| io::Error::new(io::ErrorKind::NotFound, "XDG_RUNTIME_DIR is not set"))?;
    Ok(PathBuf::from(dir).join("cosmic-window-keys.sock"))
}

/// Sends `command` to the daemon. Fails if no daemon listens.
pub fn send(command: &str) -> io::Result<()> {
    let mut stream = UnixStream::connect(socket_path()?)?;
    let token = std::env::var("XDG_ACTIVATION_TOKEN").unwrap_or_default();
    stream.write_all(format!("{command}\n{token}\n").as_bytes())?;
    stream.shutdown(std::net::Shutdown::Write)
}

/// Listens on the socket. Fails if another daemon already answers on it;
/// removes a stale socket left by one that died.
pub fn listen() -> io::Result<UnixListener> {
    let path = socket_path()?;
    if UnixStream::connect(&path).is_ok() {
        return Err(io::Error::new(
            io::ErrorKind::AddrInUse,
            "another cosmic-window-keys daemon is running",
        ));
    }
    let _ = std::fs::remove_file(&path);
    let listener = UnixListener::bind(&path)?;
    listener.set_nonblocking(true)?;
    Ok(listener)
}

/// One request: the command and the activation token it carried.
pub struct Request {
    pub command: String,
    pub token: Option<String>,
}

/// Reads one request from a connection the listener accepted.
pub fn read(mut stream: UnixStream) -> io::Result<Request> {
    stream.set_nonblocking(false)?;
    stream.set_read_timeout(Some(Duration::from_millis(200)))?;
    let mut text = String::new();
    stream.read_to_string(&mut text)?;
    let mut lines = text.lines();
    let command = lines.next().unwrap_or_default().trim().to_string();
    let token = lines
        .next()
        .map(str::trim)
        .filter(|t| !t.is_empty())
        .map(String::from);
    Ok(Request { command, token })
}
