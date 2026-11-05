// Prevents additional console window on Windows in release
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod process_manager;

use process_manager::{BackendProcess, SharedBackend};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tauri::{State, WindowEvent};
use serde::Serialize;
use log::{info, error};

#[derive(Serialize)]
pub struct BackendInfo {
    pub port: u16,
    pub token: String,
    pub connected: bool,
}

#[tauri::command]
fn get_backend_info(state: State<'_, SharedBackend>) -> Result<BackendInfo, String> {
    let guard = state.lock().map_err(|e| e.to_string())?;
    if let Some(backend) = guard.as_ref() {
        Ok(BackendInfo {
            port: backend.port,
            token: backend.token.clone(),
            connected: true,
        })
    } else {
        Err("Backend process is not running".to_string())
    }
}

fn main() {
    env_logger::init();
    info!("Starting FlowForge Desktop Host...");

    let shared_backend: SharedBackend = Arc::new(Mutex::new(None));
    let backend_for_setup = Arc::clone(&shared_backend);
    let backend_for_cleanup = Arc::clone(&shared_backend);

    tauri::Builder::default()
        .manage(shared_backend)
        .invoke_handler(tauri::generate_handler![get_backend_info])
        .setup(move |_app| {
            // Spawn backend in background thread to avoid blocking UI window initialization
            let backend_arc = Arc::clone(&backend_for_setup);
            std::thread::spawn(move || {
                match BackendProcess::new() {
                    Ok(mut backend) => {
                        if let Err(e) = backend.start() {
                            error!("Failed to start backend: {}", e);
                            return;
                        }

                        if let Err(e) = backend.wait_until_ready(Duration::from_secs(5)) {
                            error!("Backend health check failed: {}", e);
                            backend.terminate();
                            return;
                        }

                        info!("Backend process active on port {}", backend.port);
                        if let Ok(mut guard) = backend_arc.lock() {
                            *guard = Some(backend);
                        }
                    }
                    Err(e) => {
                        error!("Failed to initialize backend process: {}", e);
                    }
                }
            });

            Ok(())
        })
        .on_window_event(move |_window, event| {
            if let WindowEvent::CloseRequested { .. } | WindowEvent::Destroyed = event {
                info!("Desktop window closing. Triggering backend shutdown...");
                if let Ok(mut guard) = backend_for_cleanup.lock() {
                    if let Some(mut backend) = guard.take() {
                        backend.terminate();
                    }
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running FlowForge tauri application");
}
