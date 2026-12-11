//! Window keys COSMIC lacks, bound by `setup_cosmic.sh` as `Spawn` shortcuts.
//!
//!   cosmic-window-keys next     Super+grave: next window of the focused app
//!   cosmic-window-keys prev     Super+Shift+grave: previous window
//!   cosmic-window-keys dock N   Super+N: act on dock icon N, like a click
//!   cosmic-window-keys list     print the dock items and their windows
//!   cosmic-window-keys daemon   the switcher (a systemd user service)
//!
//! COSMIC has no action for the first three (pop-os/cosmic-settings#961).
//!
//! With the daemon running, a key press only hands its command to the daemon
//! over a socket. The daemon tracks which window had focus most recently, and
//! while Super stays held it shows a switcher of the app's windows; releasing
//! Super focuses the selected one, Super+Esc cancels, and a click on a row
//! picks that window. Without the daemon, each press does its
//! own one-shot work in `oneshot`: no switcher, windows in opening order.
//! "Same app" means the same `app_id`.

mod daemon;
mod dock;
mod ipc;
mod oneshot;
mod overlay;
mod pick;
mod theme;
mod wayland;

use std::process::ExitCode;

use pick::Step;

pub enum Command {
    Cycle(Step),
    Dock(usize),
    List,
}

const USAGE: &str = "usage: cosmic-window-keys next | prev | dock N | list | daemon";

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let result = match args[..] {
        ["daemon"] => daemon::run(),
        [] | ["next"] => press("next", &Command::Cycle(Step::Next)),
        ["prev"] => press("prev", &Command::Cycle(Step::Prev)),
        ["list"] => oneshot::run(&Command::List),
        ["dock", n] => match n.parse::<usize>() {
            Ok(i) if i >= 1 => press(&format!("dock {i}"), &Command::Dock(i)),
            _ => return usage(),
        },
        _ => return usage(),
    };
    match result {
        Ok(()) => ExitCode::SUCCESS,
        Err(err) => {
            eprintln!("cosmic-window-keys: {err}");
            ExitCode::FAILURE
        }
    }
}

fn usage() -> ExitCode {
    eprintln!("{USAGE}");
    ExitCode::from(2)
}

/// A key press: hand it to the daemon, or do it here if none runs.
fn press(line: &str, command: &Command) -> Result<(), String> {
    match ipc::send(line) {
        Ok(()) => Ok(()),
        Err(_) => oneshot::run(command),
    }
}
