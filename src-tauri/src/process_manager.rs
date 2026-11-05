use std::net::{TcpListener, TcpStream};
use std::io::{Write, Read};
use std::process::{Child, Command};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use std::path::{Path, PathBuf};
use log::info;

#[cfg(windows)]
mod win32_job {
    use std::os::windows::io::RawHandle;
    use std::mem::size_of;
    use std::ptr;

    type HANDLE = *mut std::ffi::c_void;
    type BOOL = i32;
    type DWORD = u32;

    #[repr(C)]
    struct IO_COUNTERS {
        read_operation_count: u64,
        write_operation_count: u64,
        other_operation_count: u64,
        read_transfer_count: u64,
        write_transfer_count: u64,
        other_transfer_count: u64,
    }

    #[repr(C)]
    struct JOBOBJECT_BASIC_LIMIT_INFORMATION {
        per_process_user_time_limit: i64,
        per_job_user_time_limit: i64,
        limit_flags: DWORD,
        minimum_working_set_size: usize,
        maximum_working_set_size: usize,
        active_process_limit: DWORD,
        affinity: usize,
        priority_class: DWORD,
        scheduling_class: DWORD,
    }

    #[repr(C)]
    struct JOBOBJECT_EXTENDED_LIMIT_INFORMATION {
        basic_limit_information: JOBOBJECT_BASIC_LIMIT_INFORMATION,
        io_info: IO_COUNTERS,
        process_memory_limit: usize,
        job_memory_limit: usize,
        peak_process_memory_used: usize,
        peak_job_memory_used: usize,
    }

    const JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE: DWORD = 0x00002000;
    const JOB_OBJECT_EXTENDED_LIMIT_INFORMATION: i32 = 9;

    extern "system" {
        fn CreateJobObjectW(lpJobAttributes: *mut std::ffi::c_void, lpName: *const u16) -> HANDLE;
        fn SetInformationJobObject(
            hJob: HANDLE,
            JobObjectInformationClass: i32,
            lpJobObjectInformation: *const std::ffi::c_void,
            cbJobObjectInformationLength: DWORD,
        ) -> BOOL;
        fn AssignProcessToJobObject(hJob: HANDLE, hProcess: HANDLE) -> BOOL;
        fn CloseHandle(hObject: HANDLE) -> BOOL;
    }

    pub struct Win32Job(HANDLE);

    unsafe impl Send for Win32Job {}

    impl Win32Job {
        pub fn create() -> Result<Self, String> {
            unsafe {
                let job = CreateJobObjectW(ptr::null_mut(), ptr::null());
                if job.is_null() {
                    return Err("Failed to create Win32 Job Object".to_string());
                }

                let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
                info.basic_limit_information.limit_flags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;

                let res = SetInformationJobObject(
                    job,
                    JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                    &info as *const _ as *const std::ffi::c_void,
                    size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as DWORD,
                );

                if res == 0 {
                    CloseHandle(job);
                    return Err("Failed to set Job Object kill-on-close limit".to_string());
                }

                Ok(Self(job))
            }
        }

        pub fn assign_process(&self, process_handle: RawHandle) -> Result<(), String> {
            unsafe {
                let res = AssignProcessToJobObject(self.0, process_handle as HANDLE);
                if res == 0 {
                    Err("Failed to assign process to Job Object".to_string())
                } else {
                    Ok(())
                }
            }
        }
    }

    impl Drop for Win32Job {
        fn drop(&mut self) {
            unsafe {
                if !self.0.is_null() {
                    CloseHandle(self.0);
                }
            }
        }
    }
}

pub struct BackendProcess {
    pub child: Option<Child>,
    pub port: u16,
    pub token: String,
    #[cfg(windows)]
    pub job: Option<win32_job::Win32Job>,
}

impl BackendProcess {
    pub fn new() -> Result<Self, String> {
        let port = Self::find_available_port()?;
        let token = Self::generate_token();
        Ok(Self {
            child: None,
            port,
            token,
            #[cfg(windows)]
            job: None,
        })
    }

    pub fn find_available_port() -> Result<u16, String> {
        let listener = TcpListener::bind("127.0.0.1:0")
            .map_err(|e| format!("Failed to bind ephemeral port on loopback: {}", e))?;
        let port = listener.local_addr()
            .map_err(|e| format!("Failed to get local port: {}", e))?
            .port();
        drop(listener);
        Ok(port)
    }

    pub fn generate_token() -> String {
        use rand::RngCore;
        let mut bytes = [0u8; 32];
        rand::thread_rng().fill_bytes(&mut bytes);
        let mut hex = String::with_capacity(64);
        for b in bytes {
            hex.push_str(&format!("{:02x}", b));
        }
        hex
    }

    pub fn resolve_project_root() -> PathBuf {
        let current = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
        if current.join("engine").exists() {
            current
        } else if current.join("..").join("engine").exists() {
            current.join("..").canonicalize().unwrap_or_else(|_| current.join(".."))
        } else {
            current
        }
    }

    pub fn resolve_python_path(root: &Path) -> PathBuf {
        if cfg!(windows) {
            let venv_script = root.join(".venv").join("Scripts").join("python.exe");
            if venv_script.exists() {
                venv_script
            } else {
                PathBuf::from("python")
            }
        } else {
            let venv_bin = root.join(".venv").join("bin").join("python");
            if venv_bin.exists() {
                venv_bin
            } else {
                PathBuf::from("python3")
            }
        }
    }

    pub fn start_with_command(&mut self, program: &Path, args: &[&str], work_dir: &Path) -> Result<(), String> {
        info!("Spawning process: {:?} with args {:?} in {:?}", program, args, work_dir);
        let child = Command::new(program)
            .args(args)
            .current_dir(work_dir)
            .spawn()
            .map_err(|e| format!("Failed to spawn process {:?}: {}", program, e))?;

        #[cfg(windows)]
        {
            use std::os::windows::io::AsRawHandle;
            if let Ok(job) = win32_job::Win32Job::create() {
                if let Err(e) = job.assign_process(child.as_raw_handle()) {
                    log::warn!("Could not assign backend process to Job Object: {}", e);
                } else {
                    info!("Backend process successfully assigned to Windows Job Object (Kill-on-Close guaranteed).");
                    self.job = Some(job);
                }
            }
        }

        self.child = Some(child);
        Ok(())
    }

    pub fn start(&mut self) -> Result<(), String> {
        let root = Self::resolve_project_root();
        let python_path = Self::resolve_python_path(&root);

        info!("Spawning FlowForge Python backend with executable {:?} on port {}", python_path, self.port);

        let token_clone = self.token.clone();
        let port_str = self.port.to_string();
        let args = [
            "-m", "engine.main",
            "--host", "127.0.0.1",
            "--port", &port_str,
            "--token", &token_clone,
        ];

        self.start_with_command(&python_path, &args, &root)
    }

    pub fn wait_until_ready(&self, timeout: Duration) -> Result<(), String> {
        let start = Instant::now();

        while start.elapsed() < timeout {
            if let Ok(mut stream) = TcpStream::connect(("127.0.0.1", self.port)) {
                let _ = stream.set_read_timeout(Some(Duration::from_millis(400)));
                let _ = stream.set_write_timeout(Some(Duration::from_millis(400)));
                let req = format!("GET /health HTTP/1.1\r\nHost: 127.0.0.1:{}\r\nConnection: close\r\n\r\n", self.port);
                if stream.write_all(req.as_bytes()).is_ok() {
                    let mut buf = [0u8; 128];
                    if let Ok(n) = stream.read(&mut buf) {
                        let resp = String::from_utf8_lossy(&buf[..n]);
                        if resp.contains("200 OK") {
                            info!("Backend health confirmed on port {}", self.port);
                            return Ok(());
                        }
                    }
                }
            }
            std::thread::sleep(Duration::from_millis(100));
        }

        Err(format!("Backend failed to become ready within {:?}", timeout))
    }

    pub fn terminate(&mut self) {
        if let Some(mut child) = self.child.take() {
            let pid = child.id();
            info!("Shutting down backend process (PID {})", pid);

            // On Windows, terminate child process tree cleanly
            #[cfg(windows)]
            {
                let _ = Command::new("taskkill")
                    .arg("/F")
                    .arg("/T")
                    .arg("/PID")
                    .arg(pid.to_string())
                    .output();
            }

            let _ = child.kill();
            let _ = child.wait();
            info!("Backend process PID {} terminated.", pid);
        }
    }
}

impl Drop for BackendProcess {
    fn drop(&mut self) {
        self.terminate();
    }
}

pub type SharedBackend = Arc<Mutex<Option<BackendProcess>>>;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_ephemeral_port_allocation() {
        let port1 = BackendProcess::find_available_port().expect("Port allocation should succeed");
        assert!(port1 > 1024, "Ephemeral port should be in unprivileged range");

        let port2 = BackendProcess::find_available_port().expect("Second port allocation should succeed");
        assert!(port2 > 1024, "Second ephemeral port should be in unprivileged range");

        // Verify that the allocated port can actually be bound immediately
        let listener = TcpListener::bind(format!("127.0.0.1:{}", port1));
        assert!(listener.is_ok(), "Allocated ephemeral port was not properly released");
    }

    #[test]
    fn test_session_token_generation() {
        let token1 = BackendProcess::generate_token();
        assert_eq!(token1.len(), 64, "Token must be 64 hex characters (32 bytes)");
        assert!(token1.chars().all(|c| c.is_ascii_hexdigit()), "Token must be hex characters only");

        let token2 = BackendProcess::generate_token();
        assert_ne!(token1, token2, "Successive tokens must be cryptographically random and unique");
    }

    #[test]
    fn test_invalid_backend_configuration() {
        let mut backend = BackendProcess {
            child: None,
            port: 9999,
            token: "test_token".to_string(),
            #[cfg(windows)]
            job: None,
        };

        let dummy_prog = PathBuf::from("non_existent_executable_123456.xyz");
        let result = backend.start_with_command(&dummy_prog, &[], Path::new("."));
        assert!(result.is_err(), "Starting non-existent executable must fail gracefully");
        assert!(backend.child.is_none(), "Child handle must remain None on failure");
    }

    #[test]
    fn test_supervision_timeout_when_backend_not_responding() {
        // Allocate a free port but do not start any listener on it
        let free_port = BackendProcess::find_available_port().unwrap();
        let backend = BackendProcess {
            child: None,
            port: free_port,
            token: "test_token".to_string(),
            #[cfg(windows)]
            job: None,
        };

        let timeout = Duration::from_millis(300);
        let result = backend.wait_until_ready(timeout);
        assert!(result.is_err(), "wait_until_ready must timeout when no listener is available");
        assert!(result.unwrap_err().contains("failed to become ready"));
    }

    #[test]
    fn test_shutdown_idempotency_and_cleanup() {
        let mut backend = BackendProcess {
            child: None,
            port: 9999,
            token: "test_token".to_string(),
            #[cfg(windows)]
            job: None,
        };

        // Terminating when child is None must not panic
        backend.terminate();
        assert!(backend.child.is_none());

        // Spawn a short-lived sleep process to test real process kill
        let root = BackendProcess::resolve_project_root();
        let python_path = BackendProcess::resolve_python_path(&root);
        let spawn_res = backend.start_with_command(
            &python_path,
            &["-c", "import time; time.sleep(30)"],
            &root,
        );

        if spawn_res.is_ok() {
            assert!(backend.child.is_some());
            backend.terminate();
            assert!(backend.child.is_none(), "Child handle must be cleared after termination");

            // Calling terminate again must remain idempotent
            backend.terminate();
            assert!(backend.child.is_none());
        }
    }

    #[cfg(windows)]
    #[test]
    fn test_win32_job_object_creation() {
        let job = win32_job::Win32Job::create();
        assert!(job.is_ok(), "Win32 Job Object creation with kill-on-close must succeed");
    }
}
