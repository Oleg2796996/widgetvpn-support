# ESP32 COM Port Access on HP (Windows + WSL2)

## The Problem
Standard Python (`python3`) and PowerShell scripts executed within WSL2 often fail to see Windows COM ports because they look for Linux-style devices (`/dev/ttyUSBx`) which aren't mapped by default. Direct PowerShell calls can also suffer from encoding/interpolation issues (the "krakozyabry" effect).

## The "Golden" Solution (100% Working)
To interact with COM ports from WSL2, you must bypass the WSL environment and execute the command using the **native Windows Python interpreter** via `powershell.exe`.

### 🛠 The Magic Command Template:
```bash
powershell.exe -Command "python -c \"[PYTHON_CODE_HERE]\""
```

### 📝 Example: Quick Port Read (One-shot)
To read data from a port (e.g., COM6) without locking it:
```bash
powershell.exe -Command "python -c \"import serial; s = serial.Serial('COM6', 115200, timeout=1); s.write(b'\r\n'); print(s.read(100).decode('utf-8', 'replace')); s.close()\""
```

## Key Rules for Future Use:
1. **Use `python` NOT `python3`**: Inside the `powershell.exe` call, use `python`. This targets the Windows installation of Python, which has native access to the Windows Hardware Abstraction Layer (HAL) and COM ports.
2. **Avoid Complex Scripts in PowerShell**: Do not try to write multi-line logic inside `powershell.exe -Command` strings; they often break due to quote escaping and character encoding. Keep it to simple `python -c` calls.
3. **Baud Rate**: Always use `115200` for RuView ESP32-S3 boards.
4. **Nudge the Board**: Many boards stay silent until they receive a character. Sending `b'\r\n'` often triggers a boot-log or status update.

## Hardware Mapping (Current Setup)
- **Receiver**: Typically identified by `yield=...pps`, `motion=...`, `presence=...` in logs.
- **Transmitter**: Typically identifies as a node with `yield=0pps` (since it's the source).
