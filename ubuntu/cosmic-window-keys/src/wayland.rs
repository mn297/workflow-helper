//! One short session with the compositor: read every window, then act on one.

use std::time::Duration;

use cosmic_client_toolkit::{
    GlobalData,
    cosmic_protocols::{
        toplevel_info::v1::client::{
            zcosmic_toplevel_handle_v1::{State, ZcosmicToplevelHandleV1},
            zcosmic_toplevel_info_v1::ZcosmicToplevelInfoV1,
        },
        toplevel_management::v1::client::zcosmic_toplevel_manager_v1::ZcosmicToplelevelManagementCapabilitiesV1 as Capability,
    },
    sctk::{
        self,
        registry::{ProvidesRegistryState, RegistryState},
    },
    toplevel_info::{ToplevelInfoHandler, ToplevelInfoState, ToplevelUserData},
    toplevel_management::{ToplevelManagerHandler, ToplevelManagerState},
    wayland_client::{
        Connection, Dispatch, EventQueue, QueueHandle, WEnum, delegate_dispatch,
        event_created_child,
        globals::registry_queue_init,
        protocol::wl_seat::{self, WlSeat},
    },
    wayland_protocols::ext::foreign_toplevel_list::v1::client::{
        ext_foreign_toplevel_handle_v1::ExtForeignToplevelHandleV1,
        ext_foreign_toplevel_list_v1::{self, ExtForeignToplevelListV1},
    },
};

/// A window as COSMIC reported it, in the order the windows opened.
pub struct Window {
    pub app_id: String,
    pub title: String,
    pub focused: bool,
    pub minimized: bool,
    handle: ZcosmicToplevelHandleV1,
}

pub struct Session {
    app: App,
    queue: EventQueue<App>,
    seat: WlSeat,
}

impl Session {
    /// Connects and asks COSMIC for every window. Call `wait` before `windows`.
    pub fn connect() -> Result<Self, String> {
        let conn = Connection::connect_to_env().map_err(|e| format!("no Wayland session: {e}"))?;
        let (globals, mut queue) = registry_queue_init::<App>(&conn).map_err(|e| e.to_string())?;
        let qh = queue.handle();
        let registry_state = RegistryState::new(&globals);
        let toplevel_info = ToplevelInfoState::try_new(&registry_state, &qh)
            .ok_or("the compositor lacks ext_foreign_toplevel_list_v1")?;
        if toplevel_info.cosmic_toplevel_info.is_none() {
            return Err(
                "the compositor lacks zcosmic_toplevel_info_v1 v2+: is this COSMIC?".into(),
            );
        }
        let manager = ToplevelManagerState::try_new(&registry_state, &qh)
            .ok_or("the compositor lacks zcosmic_toplevel_manager_v1")?;
        let seat: WlSeat = globals
            .bind(&qh, 1..=1, ())
            .map_err(|e| format!("no wl_seat: {e}"))?;
        let mut app = App {
            registry_state,
            toplevel_info,
            manager,
            announced: 0,
            info_done: false,
        };

        // A shortcut must never hang: give up if COSMIC does not answer.
        std::thread::spawn(|| {
            std::thread::sleep(Duration::from_secs(2));
            eprintln!("cosmic-window-keys: no answer from COSMIC within 2 s");
            std::process::exit(1);
        });

        // Returns once the list has announced every window. While
        // dispatching, cctk asks COSMIC for each window's cosmic handle.
        queue.roundtrip(&mut app).map_err(|e| e.to_string())?;
        app.info_done = false;
        Ok(Self { app, queue, seat })
    }

    /// Waits for every window's state (activated, minimized, ...). COSMIC
    /// sends it at its next refresh, about 150 ms after `connect`, and sends
    /// `zcosmic_toplevel_info_v1.done` only one refresh later. So stop as soon
    /// as every announced window has its state; done is the fallback if a
    /// window never gets one.
    pub fn wait(&mut self) -> Result<(), String> {
        while !self.app.complete() {
            self.queue
                .blocking_dispatch(&mut self.app)
                .map_err(|e| e.to_string())?;
        }
        Ok(())
    }

    pub fn windows(&self) -> Vec<Window> {
        self.app
            .toplevel_info
            .toplevels()
            .filter_map(|t| {
                Some(Window {
                    app_id: t.app_id.clone(),
                    title: t.title.clone(),
                    focused: t.state.contains(&State::Activated),
                    minimized: t.state.contains(&State::Minimized),
                    handle: t.cosmic_toplevel.clone()?,
                })
            })
            .collect()
    }

    pub fn focus(&self, w: &Window) {
        if w.minimized {
            self.app.manager.manager.unset_minimized(&w.handle);
        }
        self.app.manager.manager.activate(&w.handle, &self.seat);
    }

    pub fn minimize(&self, w: &Window) {
        self.app.manager.manager.set_minimized(&w.handle);
    }

    /// Returns once COSMIC has handled every request, so none is lost at exit.
    pub fn finish(mut self) -> Result<(), String> {
        self.queue
            .roundtrip(&mut self.app)
            .map_err(|e| e.to_string())?;
        Ok(())
    }
}

struct App {
    registry_state: RegistryState,
    toplevel_info: ToplevelInfoState,
    manager: ToplevelManagerState,
    /// Windows the list announced.
    announced: usize,
    /// Set by `zcosmic_toplevel_info_v1.done`.
    info_done: bool,
}

impl App {
    /// True once every announced window has its COSMIC state.
    fn complete(&self) -> bool {
        self.info_done || self.toplevel_info.toplevels().count() >= self.announced
    }
}

impl ProvidesRegistryState for App {
    fn registry(&mut self) -> &mut RegistryState {
        &mut self.registry_state
    }
    sctk::registry_handlers!();
}

impl ToplevelInfoHandler for App {
    fn toplevel_info_state(&mut self) -> &mut ToplevelInfoState {
        &mut self.toplevel_info
    }
    fn new_toplevel(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &ExtForeignToplevelHandleV1,
    ) {
    }
    fn update_toplevel(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &ExtForeignToplevelHandleV1,
    ) {
    }
    fn toplevel_closed(
        &mut self,
        _: &Connection,
        _: &QueueHandle<Self>,
        _: &ExtForeignToplevelHandleV1,
    ) {
    }
    fn info_done(&mut self, _: &Connection, _: &QueueHandle<Self>) {
        self.info_done = true;
    }
}

impl ToplevelManagerHandler for App {
    fn toplevel_manager_state(&mut self) -> &mut ToplevelManagerState {
        &mut self.manager
    }
    fn capabilities(&mut self, _: &Connection, _: &QueueHandle<Self>, _: Vec<WEnum<Capability>>) {}
}

// The seat is only an argument to activate; its events do not matter here.
impl Dispatch<WlSeat, ()> for App {
    fn event(
        _: &mut Self,
        _: &WlSeat,
        _: wl_seat::Event,
        (): &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
    }
}

// cctk keeps its window count private, so count the list's announcements
// here, then hand each event to cctk. This replaces the list line of
// cosmic_client_toolkit::delegate_toplevel_info!; the other three follow it.
impl Dispatch<ExtForeignToplevelListV1, GlobalData> for App {
    fn event(
        state: &mut Self,
        proxy: &ExtForeignToplevelListV1,
        event: ext_foreign_toplevel_list_v1::Event,
        data: &GlobalData,
        conn: &Connection,
        qh: &QueueHandle<Self>,
    ) {
        if matches!(event, ext_foreign_toplevel_list_v1::Event::Toplevel { .. }) {
            state.announced += 1;
        }
        <ToplevelInfoState as Dispatch<ExtForeignToplevelListV1, GlobalData, Self>>::event(
            state, proxy, event, data, conn, qh,
        );
    }

    event_created_child!(App, ExtForeignToplevelListV1, [
        ext_foreign_toplevel_list_v1::EVT_TOPLEVEL_OPCODE => (ExtForeignToplevelHandleV1, ToplevelUserData::default())
    ]);
}
delegate_dispatch!(App: [ZcosmicToplevelInfoV1: GlobalData] => ToplevelInfoState);
delegate_dispatch!(App: [ZcosmicToplevelHandleV1: GlobalData] => ToplevelInfoState);
delegate_dispatch!(App: [ExtForeignToplevelHandleV1: ToplevelUserData] => ToplevelInfoState);

sctk::delegate_registry!(App);
cosmic_client_toolkit::delegate_toplevel_manager!(App);
