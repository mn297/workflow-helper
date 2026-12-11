//! The switcher: a resident process that keeps COSMIC's window list, remembers
//! which window had focus most recently, and shows the switcher while Super
//! stays held.
//!
//! A key press reaches it as one line on a socket (`ipc`). For `next`, it
//! opens a layer surface (a panel above every window) that takes the
//! keyboard, so it sees Super go up: then it focuses the selected window and
//! closes. The panel stays invisible for `SHOW_DELAY`, so a quick tap of
//! Super+grave switches without a flash, like Alt+Tab on GNOME.
//!
//! While the panel is open it turns COSMIC's shortcuts off (the keyboard
//! shortcuts inhibit protocol), so keys held with Super reach the panel:
//! Super+Esc cancels instead of locking the screen, and Super+click on a
//! window does not start a move.

use std::{
    collections::HashSet,
    io,
    time::{Duration, Instant},
};

use calloop::{
    EventLoop, Interest, LoopHandle, Mode, PostAction,
    generic::Generic,
    timer::{TimeoutAction, Timer},
};
use calloop_wayland_source::WaylandSource;
use cosmic_client_toolkit::{
    cosmic_protocols::{
        toplevel_info::v1::client::zcosmic_toplevel_handle_v1::State,
        toplevel_management::v1::client::zcosmic_toplevel_manager_v1::ZcosmicToplelevelManagementCapabilitiesV1 as Capability,
    },
    sctk::{
        self,
        compositor::{CompositorHandler, CompositorState},
        output::{OutputHandler, OutputState},
        registry::{ProvidesRegistryState, RegistryState},
        seat::{
            Capability as SeatCapability, SeatHandler, SeatState,
            keyboard::{KeyEvent, KeyboardHandler, Keysym, Modifiers, RawModifiers},
            pointer::{PointerEvent, PointerEventKind, PointerHandler},
        },
        shell::{
            WaylandSurface,
            wlr_layer::{
                Anchor, KeyboardInteractivity, Layer, LayerShell, LayerShellHandler, LayerSurface,
                LayerSurfaceConfigure,
            },
        },
        shm::{Shm, ShmHandler, slot::SlotPool},
    },
    toplevel_info::{ToplevelInfoHandler, ToplevelInfoState},
    toplevel_management::{ToplevelManagerHandler, ToplevelManagerState},
    wayland_client::{
        Connection, Dispatch, QueueHandle, WEnum,
        globals::registry_queue_init,
        protocol::{
            wl_keyboard::WlKeyboard, wl_output::WlOutput, wl_pointer::WlPointer, wl_seat::WlSeat,
            wl_shm, wl_surface::WlSurface,
        },
    },
    wayland_protocols::ext::foreign_toplevel_list::v1::client::ext_foreign_toplevel_handle_v1::ExtForeignToplevelHandleV1 as Handle,
    wayland_protocols::wp::keyboard_shortcuts_inhibit::zv1::client::{
        zwp_keyboard_shortcuts_inhibit_manager_v1::{
            self, ZwpKeyboardShortcutsInhibitManagerV1 as InhibitManager,
        },
        zwp_keyboard_shortcuts_inhibitor_v1::{self, ZwpKeyboardShortcutsInhibitorV1 as Inhibitor},
    },
};
use freedesktop_desktop_entry::{self as fde, DesktopEntry};

use crate::{
    dock, ipc,
    overlay::{self, Model, Painter},
    pick::{self, Choice, Step},
    theme::Theme,
};

/// Prints each step of the switcher, so a press that did the wrong thing can
/// be explained. Under systemd the journal stores the lines at debug priority
/// (`journalctl --user -u cosmic-window-keys`); in a terminal they print only
/// with `COSMIC_WINDOW_KEYS_TRACE` set.
macro_rules! trace {
    ($($arg:tt)*) => {
        if let Some(prefix) = *TRACE {
            eprintln!("{prefix}{}", format_args!($($arg)*));
        }
    };
}
static TRACE: std::sync::LazyLock<Option<&str>> = std::sync::LazyLock::new(|| {
    if stderr_is_journal() {
        Some("<7>")
    } else if std::env::var_os("COSMIC_WINDOW_KEYS_TRACE").is_some() {
        Some("trace: ")
    } else {
        None
    }
});

/// True if stderr is the journal stream systemd set up: `JOURNAL_STREAM`
/// names its device and inode. Children inherit the variable but not
/// always the stream, so match both.
fn stderr_is_journal() -> bool {
    use std::os::unix::fs::MetadataExt;
    let Some(stream) = std::env::var("JOURNAL_STREAM").ok() else {
        return false;
    };
    std::fs::metadata("/proc/self/fd/2").is_ok_and(|m| stream == format!("{}:{}", m.dev(), m.ino()))
}

/// How long the panel stays invisible after it opens.
const SHOW_DELAY: Duration = Duration::from_millis(120);
/// If the panel gets no keyboard by then, Super's release cannot be seen:
/// switch to the selection and close.
const FOCUS_TIMEOUT: Duration = Duration::from_millis(600);
/// A window the daemon focused counts as focused for this long, until COSMIC
/// reports it, so a fast second press starts from the right window.
const PENDING_FOCUS: Duration = Duration::from_secs(1);
/// Desktop entries reload at most this often, when an app id finds none.
const ENTRY_RELOAD: Duration = Duration::from_secs(10);

pub fn run() -> Result<(), String> {
    let conn = Connection::connect_to_env().map_err(|e| format!("no Wayland session: {e}"))?;
    let (globals, queue) = registry_queue_init::<Daemon>(&conn).map_err(|e| e.to_string())?;
    let qh = queue.handle();
    let registry_state = RegistryState::new(&globals);
    let toplevel_info = ToplevelInfoState::try_new(&registry_state, &qh)
        .ok_or("the compositor lacks ext_foreign_toplevel_list_v1")?;
    let manager = ToplevelManagerState::try_new(&registry_state, &qh)
        .ok_or("the compositor lacks zcosmic_toplevel_manager_v1")?;
    let compositor = CompositorState::bind(&globals, &qh).map_err(|e| e.to_string())?;
    let layer_shell = LayerShell::bind(&globals, &qh).map_err(|e| e.to_string())?;
    let shm = Shm::bind(&globals, &qh).map_err(|e| e.to_string())?;
    let pool = SlotPool::new(512 * 512 * 4, &shm).map_err(|e| e.to_string())?;
    let listener = ipc::listen().map_err(|e| format!("socket: {e}"))?;
    // Without it the switcher still works, but COSMIC keeps its shortcuts.
    let inhibit = globals.bind::<InhibitManager, _, _>(&qh, 1..=1, ()).ok();

    let mut event_loop: EventLoop<Daemon> = EventLoop::try_new().map_err(|e| e.to_string())?;
    let handle = event_loop.handle();
    WaylandSource::new(conn, queue)
        .insert(handle.clone())
        .map_err(|e| e.to_string())?;
    handle
        .insert_source(
            Generic::new(listener, Interest::READ, Mode::Level),
            |_, listener, daemon: &mut Daemon| {
                loop {
                    match listener.accept() {
                        Ok((stream, _)) => match ipc::read(stream) {
                            Ok(req) => daemon.request(&req.command, req.token.as_deref()),
                            Err(e) => eprintln!("cosmic-window-keys: request: {e}"),
                        },
                        Err(e) if e.kind() == io::ErrorKind::WouldBlock => break,
                        Err(e) => return Err(e),
                    }
                }
                Ok(PostAction::Continue)
            },
        )
        .map_err(|e| e.to_string())?;

    let languages = fde::get_languages_from_env();
    let mut daemon = Daemon {
        registry_state,
        seat_state: SeatState::new(&globals, &qh),
        output_state: OutputState::new(&globals, &qh),
        compositor,
        layer_shell,
        shm,
        pool,
        toplevel_info,
        manager,
        keyboard: None,
        pointer: None,
        inhibit,
        modifiers: Modifiers::default(),
        mru: Vec::new(),
        active: HashSet::new(),
        pending: None,
        entries: dock::desktop_entries(),
        entries_loaded: Instant::now(),
        languages,
        painter: Painter::new(),
        switcher: None,
        next_id: 0,
        handle,
        qh,
    };
    eprintln!("cosmic-window-keys: daemon ready");
    event_loop
        .run(None, &mut daemon, |_| {})
        .map_err(|e| e.to_string())
}

/// A window, with what the switcher needs to know about it.
struct Win {
    handle: Handle,
    app_id: String,
    title: String,
    focused: bool,
    minimized: bool,
    output: Option<WlOutput>,
}

/// The open panel.
struct Switcher {
    id: u64,
    /// Dock key of the app whose windows it lists.
    key: String,
    group: Vec<Handle>,
    model: Model,
    layer: LayerSurface,
    /// Logical size.
    size: (u32, u32),
    scale: u32,
    configured: bool,
    /// Past `SHOW_DELAY`: draw the panel, not a clear surface.
    visible: bool,
    /// The panel has the keyboard.
    focused: bool,
    /// Keeps COSMIC's shortcuts off while the panel is open.
    inhibitor: Option<Inhibitor>,
}

impl Drop for Switcher {
    fn drop(&mut self) {
        // Shortcuts come back first; the layer surface goes with the fields.
        if let Some(inhibitor) = self.inhibitor.take() {
            inhibitor.destroy();
        }
    }
}

struct Daemon {
    registry_state: RegistryState,
    seat_state: SeatState,
    output_state: OutputState,
    compositor: CompositorState,
    layer_shell: LayerShell,
    shm: Shm,
    pool: SlotPool,
    toplevel_info: ToplevelInfoState,
    manager: ToplevelManagerState,
    keyboard: Option<WlKeyboard>,
    pointer: Option<WlPointer>,
    inhibit: Option<InhibitManager>,
    modifiers: Modifiers,
    /// Every window, most recently focused first.
    mru: Vec<Handle>,
    /// Windows COSMIC reports as activated.
    active: HashSet<Handle>,
    /// The window this daemon last focused, and when.
    pending: Option<(Handle, Instant)>,
    entries: Vec<DesktopEntry>,
    entries_loaded: Instant,
    languages: Vec<String>,
    painter: Painter,
    switcher: Option<Switcher>,
    next_id: u64,
    handle: LoopHandle<'static, Daemon>,
    qh: QueueHandle<Daemon>,
}

impl Daemon {
    fn request(&mut self, command: &str, token: Option<&str>) {
        trace!(
            "request {command:?}, switcher open: {}",
            self.switcher.is_some()
        );
        let words: Vec<&str> = command.split_whitespace().collect();
        match words[..] {
            ["next"] => self.cycle(Step::Next),
            ["prev"] => self.cycle(Step::Prev),
            ["dock", n] => match n.parse::<usize>() {
                Ok(n) if n >= 1 => self.dock(n, token),
                _ => eprintln!("cosmic-window-keys: bad request {command:?}"),
            },
            _ => eprintln!("cosmic-window-keys: bad request {command:?}"),
        }
    }

    /// Windows in the order they opened (the dock's order for unpinned apps).
    fn windows(&self) -> Vec<Win> {
        let pending = self
            .pending
            .as_ref()
            .filter(|(_, at)| at.elapsed() < PENDING_FOCUS)
            .map(|(h, _)| h);
        self.toplevel_info
            .toplevels()
            .filter(|t| t.cosmic_toplevel.is_some())
            .map(|t| Win {
                handle: t.foreign_toplevel.clone(),
                app_id: t.app_id.clone(),
                title: t.title.clone(),
                focused: pending.map_or_else(
                    || t.state.contains(&State::Activated),
                    |p| *p == t.foreign_toplevel,
                ),
                minimized: t.state.contains(&State::Minimized),
                output: t.output.iter().next().cloned(),
            })
            .collect()
    }

    /// Position in the focus history; windows never focused sort last.
    fn rank(&self, handle: &Handle) -> usize {
        self.mru
            .iter()
            .position(|h| h == handle)
            .unwrap_or(usize::MAX)
    }

    fn by_recent_use(&self, mut windows: Vec<Win>) -> Vec<Win> {
        windows.sort_by_key(|w| self.rank(&w.handle));
        windows
    }

    /// The dock's key for an app id. Reloads the desktop entries when none
    /// matches, at most every `ENTRY_RELOAD`, to catch newly installed apps.
    fn key_for(&mut self, app_id: &str) -> String {
        let key = dock::key_for(&self.entries, app_id);
        if key == app_id
            && dock::entry_for(&self.entries, &key).is_none()
            && self.entries_loaded.elapsed() > ENTRY_RELOAD
        {
            self.entries = dock::desktop_entries();
            self.entries_loaded = Instant::now();
            return dock::key_for(&self.entries, app_id);
        }
        key
    }

    /// Super+grave: start or advance the switcher over the focused app.
    fn cycle(&mut self, step: Step) {
        if self.switcher.is_some() {
            self.step(step);
            return;
        }
        let windows = self.by_recent_use(self.windows());
        let Some(app_id) = windows
            .iter()
            .find(|w| w.focused)
            .map(|w| w.app_id.clone())
            .filter(|id| !id.is_empty())
        else {
            return;
        };
        let group: Vec<Win> = windows.into_iter().filter(|w| w.app_id == app_id).collect();
        if group.len() < 2 {
            return;
        }
        let from = group.iter().position(|w| w.focused).unwrap_or(0);
        let key = self.key_for(&app_id);
        let start = pick::cycle(group.len(), from, step);
        self.open(key, group, start);
    }

    /// Super+N: act on dock item N like a click, but with several windows and
    /// the app focused, open the switcher instead of the dock's popup.
    fn dock(&mut self, n: usize, token: Option<&str>) {
        let windows = self.windows();
        let pinned: Vec<String> = match dock::favorites() {
            Ok(favorites) => favorites.iter().map(|f| self.key_for(f)).collect(),
            Err(e) => {
                eprintln!("cosmic-window-keys: {e}");
                Vec::new()
            }
        };
        let keys: Vec<String> = windows.iter().map(|w| self.key_for(&w.app_id)).collect();
        let Some(key) = pick::dock_order(&pinned, &keys).into_iter().nth(n - 1) else {
            return;
        };
        if let Some(s) = &self.switcher {
            if s.key == key {
                self.step(Step::Next);
                return;
            }
            self.switcher = None;
        }
        let mine: Vec<Win> = windows
            .into_iter()
            .zip(&keys)
            .filter(|(_, k)| **k == key)
            .map(|(w, _)| w)
            .collect();
        let mine = self.by_recent_use(mine);
        let states: Vec<(bool, bool)> = mine.iter().map(|w| (w.focused, w.minimized)).collect();
        match pick::dock_choice(&states) {
            Choice::Launch => match dock::entry_for(&self.entries, &key) {
                Some(entry) => {
                    if let Err(e) = dock::launch(entry, token) {
                        eprintln!("cosmic-window-keys: {e}");
                    }
                }
                None => eprintln!("cosmic-window-keys: no desktop entry for {key}"),
            },
            Choice::Focus(i) => self.focus(&mine[i].handle),
            Choice::Minimize(i) => self.minimize(&mine[i].handle),
            Choice::Cycle { from } => {
                let start = pick::cycle(mine.len(), from, Step::Next);
                self.open(key, mine, start);
            }
        }
    }

    fn focus(&mut self, handle: &Handle) {
        let Some(info) = self.toplevel_info.info(handle) else {
            return;
        };
        let Some(cosmic) = info.cosmic_toplevel.as_ref() else {
            return;
        };
        let Some(seat) = self.seat_state.seats().next() else {
            return;
        };
        if info.state.contains(&State::Minimized) {
            self.manager.manager.unset_minimized(cosmic);
        }
        self.manager.manager.activate(cosmic, &seat);
        pick::touch(&mut self.mru, handle.clone());
        self.pending = Some((handle.clone(), Instant::now()));
    }

    fn minimize(&mut self, handle: &Handle) {
        if let Some(cosmic) = self
            .toplevel_info
            .info(handle)
            .and_then(|i| i.cosmic_toplevel.as_ref())
        {
            self.manager.manager.set_minimized(cosmic);
        }
        self.pending = None;
    }

    fn open(&mut self, key: String, group: Vec<Win>, selected: usize) {
        let entry = dock::entry_for(&self.entries, &key);
        let model = Model {
            app_name: entry
                .and_then(|e| e.name(&self.languages))
                .map_or_else(|| group[0].app_id.clone(), std::borrow::Cow::into_owned),
            icon: entry.and_then(DesktopEntry::icon).map(String::from),
            titles: group.iter().map(|w| w.title.clone()).collect(),
            selected,
        };
        // On the monitor of the focused window, else under the pointer.
        let output = group
            .iter()
            .find(|w| w.focused)
            .unwrap_or(&group[0])
            .output
            .clone();
        let scale = output
            .as_ref()
            .and_then(|o| self.output_state.info(o))
            .map_or_else(
                || {
                    self.output_state
                        .outputs()
                        .filter_map(|o| self.output_state.info(&o))
                        .map(|i| i.scale_factor)
                        .max()
                        .unwrap_or(1)
                },
                |i| i.scale_factor,
            );
        let size = self.painter.size(&model);
        let surface = self.compositor.create_surface(&self.qh);
        let layer = self.layer_shell.create_layer_surface(
            &self.qh,
            surface,
            Layer::Overlay,
            Some("cosmic-window-keys"),
            output.as_ref(),
        );
        layer.set_anchor(Anchor::empty());
        layer.set_size(size.0, size.1);
        layer.set_keyboard_interactivity(KeyboardInteractivity::Exclusive);
        let inhibitor = self
            .inhibit
            .as_ref()
            .zip(self.seat_state.seats().next())
            .map(|(m, seat)| m.inhibit_shortcuts(layer.wl_surface(), &seat, &self.qh, ()));
        layer.commit();

        let id = self.next_id;
        self.next_id += 1;
        trace!(
            "open #{id}: {} windows, selected {selected}, scale {scale}, {size:?}",
            group.len()
        );
        self.switcher = Some(Switcher {
            id,
            key,
            group: group.into_iter().map(|w| w.handle).collect(),
            model,
            layer,
            size,
            scale: u32::try_from(scale.max(1)).unwrap_or(1),
            configured: false,
            visible: false,
            focused: false,
            inhibitor,
        });
        self.after(SHOW_DELAY, id, |d| {
            if let Some(s) = &mut d.switcher {
                trace!("show #{}", s.id);
                s.visible = true;
            }
            d.draw();
        });
        self.after(FOCUS_TIMEOUT, id, |d| {
            if d.switcher.as_ref().is_some_and(|s| !s.focused) {
                eprintln!("cosmic-window-keys: the switcher got no keyboard; switching now");
                d.commit();
            }
        });
    }

    /// Runs `f` after `delay` if switcher `id` is still the open one.
    fn after(&self, delay: Duration, id: u64, f: impl Fn(&mut Self) + 'static) {
        let timer = self
            .handle
            .insert_source(Timer::from_duration(delay), move |_, (), d| {
                if d.switcher.as_ref().is_some_and(|s| s.id == id) {
                    f(d);
                }
                TimeoutAction::Drop
            });
        if let Err(e) = timer {
            eprintln!("cosmic-window-keys: timer: {e}");
        }
    }

    fn step(&mut self, step: Step) {
        if let Some(s) = &mut self.switcher {
            s.model.selected = pick::cycle(s.group.len(), s.model.selected, step);
            trace!("step {step:?}: selected {}", s.model.selected);
        }
        self.draw();
    }

    /// Focuses the selected window and closes the panel.
    fn commit(&mut self) {
        if let Some(s) = self.switcher.take() {
            let target = s.group[s.model.selected].clone();
            trace!("commit #{}: {:?}", s.id, s.model.titles[s.model.selected]);
            // Dropping the layer surface destroys it and frees the keyboard.
            drop(s);
            self.focus(&target);
        }
    }

    fn cancel(&mut self) {
        if let Some(s) = self.switcher.take() {
            trace!("cancel #{}", s.id);
        }
    }

    fn draw(&mut self) {
        let Some(s) = &mut self.switcher else {
            return;
        };
        if !s.configured {
            return;
        }
        let (w, h) = (s.size.0 * s.scale, s.size.1 * s.scale);
        let (Ok(wi), Ok(hi)) = (i32::try_from(w), i32::try_from(h)) else {
            return;
        };
        let (buffer, canvas) =
            match self
                .pool
                .create_buffer(wi, hi, wi * 4, wl_shm::Format::Argb8888)
            {
                Ok(b) => b,
                Err(e) => {
                    eprintln!("cosmic-window-keys: buffer: {e}");
                    return;
                }
            };
        if s.visible {
            let theme = Theme::load();
            let pixmap = self.painter.draw(&s.model, &theme, s.size, s.scale);
            // tiny-skia pixels are RGBA, premultiplied; ARGB8888 is the same
            // premultiplied color stored as B, G, R, A bytes.
            let (dst, _) = canvas.as_chunks_mut::<4>();
            let (src, _) = pixmap.data().as_chunks::<4>();
            for (d, &[r, g, b, a]) in dst.iter_mut().zip(src) {
                *d = [b, g, r, a];
            }
        } else {
            canvas.fill(0);
        }
        let surface = s.layer.wl_surface();
        surface.set_buffer_scale(i32::try_from(s.scale).unwrap_or(1));
        surface.damage_buffer(0, 0, wi, hi);
        if buffer.attach_to(surface).is_ok() {
            s.layer.commit();
        }
    }

    fn is_panel(&self, surface: &WlSurface) -> bool {
        self.switcher
            .as_ref()
            .is_some_and(|s| s.layer.wl_surface() == surface)
    }

    /// Notes focus changes from COSMIC's window state.
    fn track(&mut self, handle: &Handle) {
        let Some(info) = self.toplevel_info.info(handle) else {
            return;
        };
        let activated = info.state.contains(&State::Activated);
        let title = info.title.clone();
        if activated {
            if self.active.insert(handle.clone()) {
                pick::touch(&mut self.mru, handle.clone());
            }
            if self.pending.as_ref().is_some_and(|(h, _)| h == handle) {
                self.pending = None;
            }
        } else {
            self.active.remove(handle);
        }
        let mut redraw = false;
        if let Some(s) = &mut self.switcher
            && let Some(i) = s.group.iter().position(|h| h == handle)
            && s.model.titles[i] != title
        {
            s.model.titles[i] = title;
            redraw = true;
        }
        if redraw {
            self.draw();
        }
    }
}

impl ToplevelInfoHandler for Daemon {
    fn toplevel_info_state(&mut self) -> &mut ToplevelInfoState {
        &mut self.toplevel_info
    }

    fn new_toplevel(&mut self, _: &Connection, _: &QueueHandle<Self>, handle: &Handle) {
        if !self.mru.contains(handle) {
            self.mru.push(handle.clone());
        }
        self.track(handle);
    }

    fn update_toplevel(&mut self, _: &Connection, _: &QueueHandle<Self>, handle: &Handle) {
        self.track(handle);
    }

    fn toplevel_closed(&mut self, _: &Connection, _: &QueueHandle<Self>, handle: &Handle) {
        self.mru.retain(|h| h != handle);
        self.active.remove(handle);
        let Some(s) = &mut self.switcher else {
            return;
        };
        let Some(i) = s.group.iter().position(|h| h == handle) else {
            return;
        };
        s.group.remove(i);
        s.model.titles.remove(i);
        if s.group.is_empty() {
            self.cancel();
            return;
        }
        if s.model.selected >= s.group.len() || s.model.selected > i {
            s.model.selected = s.model.selected.saturating_sub(1);
        }
        self.draw();
    }
}

impl ToplevelManagerHandler for Daemon {
    fn toplevel_manager_state(&mut self) -> &mut ToplevelManagerState {
        &mut self.manager
    }
    fn capabilities(&mut self, _: &Connection, _: &QueueHandle<Self>, _: Vec<WEnum<Capability>>) {}
}

impl LayerShellHandler for Daemon {
    fn closed(&mut self, _: &Connection, _: &QueueHandle<Self>, layer: &LayerSurface) {
        if self.is_panel(layer.wl_surface()) {
            self.cancel();
        }
    }

    fn configure(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        layer: &LayerSurface,
        configure: LayerSurfaceConfigure,
        _: u32,
    ) {
        let Some(s) = &mut self.switcher else {
            return;
        };
        if s.layer.wl_surface() != layer.wl_surface() {
            return;
        }
        if configure.new_size.0 > 0 && configure.new_size.1 > 0 {
            s.size = configure.new_size;
        }
        trace!("configure #{}: {:?}", s.id, configure.new_size);
        s.configured = true;
        self.draw();
    }
}

impl CompositorHandler for Daemon {
    fn scale_factor_changed(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        surface: &WlSurface,
        factor: i32,
    ) {
        if !self.is_panel(surface) {
            return;
        }
        if let Some(s) = &mut self.switcher {
            s.scale = u32::try_from(factor.max(1)).unwrap_or(1);
        }
        self.draw();
    }
    fn transform_changed(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlSurface,
        _: sctk::reexports::client::protocol::wl_output::Transform,
    ) {
    }
    fn frame(&mut self, _: &Connection, _: &QueueHandle<Self>, _: &WlSurface, _: u32) {}
    fn surface_enter(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlSurface,
        _: &WlOutput,
    ) {
    }
    fn surface_leave(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlSurface,
        _: &WlOutput,
    ) {
    }
}

impl KeyboardHandler for Daemon {
    fn enter(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlKeyboard,
        surface: &WlSurface,
        _: u32,
        _: &[u32],
        _: &[Keysym],
    ) {
        if self.is_panel(surface)
            && let Some(s) = &mut self.switcher
        {
            trace!("keyboard enter #{}", s.id);
            s.focused = true;
        }
    }

    fn leave(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlKeyboard,
        surface: &WlSurface,
        _: u32,
    ) {
        if self.is_panel(surface) {
            self.cancel();
        }
    }

    fn press_key(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlKeyboard,
        _: u32,
        event: KeyEvent,
    ) {
        if self.switcher.is_none() {
            return;
        }
        trace!("key {:?}", event.keysym);
        let back = self.modifiers.shift;
        match event.keysym {
            Keysym::Escape => self.cancel(),
            Keysym::Return | Keysym::KP_Enter | Keysym::space => self.commit(),
            Keysym::Tab | Keysym::Right | Keysym::Down => self.step(Step::Next),
            Keysym::ISO_Left_Tab | Keysym::Left | Keysym::Up => self.step(Step::Prev),
            Keysym::grave | Keysym::asciitilde | Keysym::dead_grave | Keysym::dead_tilde => {
                self.step(if back { Step::Prev } else { Step::Next });
            }
            sym => {
                if let Some(n) = sym
                    .key_char()
                    .and_then(|c| c.to_digit(10))
                    .filter(|&n| n >= 1)
                {
                    self.dock(n as usize, None);
                }
            }
        }
    }

    fn repeat_key(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlKeyboard,
        _: u32,
        _: KeyEvent,
    ) {
    }

    fn release_key(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlKeyboard,
        _: u32,
        _: KeyEvent,
    ) {
    }

    fn update_modifiers(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlKeyboard,
        _: u32,
        modifiers: Modifiers,
        _: RawModifiers,
        _: u32,
    ) {
        if self.switcher.is_some() {
            trace!(
                "modifiers super={} shift={}",
                modifiers.logo, modifiers.shift
            );
        }
        self.modifiers = modifiers;
        if !modifiers.logo && self.switcher.as_ref().is_some_and(|s| s.focused) {
            self.commit();
        }
    }
}

impl PointerHandler for Daemon {
    /// A left click on a row focuses that window.
    fn pointer_frame(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &WlPointer,
        events: &[PointerEvent],
    ) {
        const BTN_LEFT: u32 = 0x110;
        for event in events {
            if !matches!(
                event.kind,
                PointerEventKind::Press {
                    button: BTN_LEFT,
                    ..
                }
            ) || !self.is_panel(&event.surface)
            {
                continue;
            }
            let Some(s) = &mut self.switcher else {
                return;
            };
            if let Some(i) = overlay::row_at(&s.model, event.position.1) {
                trace!("click row {i}");
                s.model.selected = i;
                self.commit();
                return;
            }
        }
    }
}

impl Dispatch<InhibitManager, ()> for Daemon {
    fn event(
        _: &mut Self,
        _: &InhibitManager,
        _: zwp_keyboard_shortcuts_inhibit_manager_v1::Event,
        (): &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
    }
}

impl Dispatch<Inhibitor, ()> for Daemon {
    fn event(
        _: &mut Self,
        _: &Inhibitor,
        event: zwp_keyboard_shortcuts_inhibitor_v1::Event,
        (): &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        trace!("shortcut inhibitor: {event:?}");
    }
}

impl SeatHandler for Daemon {
    fn seat_state(&mut self) -> &mut SeatState {
        &mut self.seat_state
    }
    fn new_seat(&mut self, _: &Connection, _: &QueueHandle<Self>, _: WlSeat) {}
    fn new_capability(
        &mut self,
        _: &Connection,
        qh: &QueueHandle<Self>,
        seat: WlSeat,
        capability: SeatCapability,
    ) {
        if capability == SeatCapability::Pointer && self.pointer.is_none() {
            match self.seat_state.get_pointer(qh, &seat) {
                Ok(p) => self.pointer = Some(p),
                Err(e) => eprintln!("cosmic-window-keys: pointer: {e}"),
            }
        }
        if capability == SeatCapability::Keyboard && self.keyboard.is_none() {
            match self.seat_state.get_keyboard(qh, &seat, None) {
                Ok(k) => self.keyboard = Some(k),
                Err(e) => eprintln!("cosmic-window-keys: keyboard: {e}"),
            }
        }
    }
    fn remove_capability(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: WlSeat,
        capability: SeatCapability,
    ) {
        if capability == SeatCapability::Keyboard
            && let Some(k) = self.keyboard.take()
        {
            k.release();
        }
        if capability == SeatCapability::Pointer
            && let Some(p) = self.pointer.take()
        {
            p.release();
        }
    }
    fn remove_seat(&mut self, _: &Connection, _: &QueueHandle<Self>, _: WlSeat) {}
}

impl OutputHandler for Daemon {
    fn output_state(&mut self) -> &mut OutputState {
        &mut self.output_state
    }
    fn new_output(&mut self, _: &Connection, _: &QueueHandle<Self>, _: WlOutput) {}
    fn update_output(&mut self, _: &Connection, _: &QueueHandle<Self>, _: WlOutput) {}
    fn output_destroyed(&mut self, _: &Connection, _: &QueueHandle<Self>, _: WlOutput) {}
}

impl ShmHandler for Daemon {
    fn shm_state(&mut self) -> &mut Shm {
        &mut self.shm
    }
}

impl ProvidesRegistryState for Daemon {
    fn registry(&mut self) -> &mut RegistryState {
        &mut self.registry_state
    }
    sctk::registry_handlers![OutputState, SeatState];
}

sctk::delegate_compositor!(Daemon);
sctk::delegate_output!(Daemon);
sctk::delegate_shm!(Daemon);
sctk::delegate_seat!(Daemon);
sctk::delegate_keyboard!(Daemon);
sctk::delegate_pointer!(Daemon);
sctk::delegate_layer!(Daemon);
sctk::delegate_registry!(Daemon);
cosmic_client_toolkit::delegate_toplevel_info!(Daemon);
cosmic_client_toolkit::delegate_toplevel_manager!(Daemon);
